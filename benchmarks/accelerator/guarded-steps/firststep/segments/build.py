"""Build the FirstStep module, combined command or Rust tests with the frozen readers."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from shlex import split
from subprocess import run
from tempfile import TemporaryDirectory
import os
import sys
import sysconfig

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
NATIVE=BASE.parent/"first-process/native"
CORE=NATIVE/"hybrid"
BYTES=BASE.parent/"bytes"


PREVIOUS=run_path(str(BASE/"skips/build.py"))
replace=PREVIOUS["replace"]


def interfaces(directory):
    """Reuse exactly the earlier ABI, readers and expression operations."""
    env=PREVIOUS["interfaces"](directory)
    engine=Path(env["RANGE_DRIVER"]).read_text()
    engine=replace(engine,"use reader::{Expr, Rule, Rules, Stmt};","use reader::Rules;")
    engine=engine[:engine.index("fn literal(")]+"""fn finish(rules:Rules,start:&[i64],left:usize,mut work:Work)->Result<Answer,String>{
        let (state,skipped)=compiler::resume(&rules.step,start,left,work.concrete>=256)?;
        work.native+=left-skipped;
        work.cycle+=skipped;
        if skipped>0 {work.strategy=42;}
        Ok(Answer{state,work})
    }

"""+engine[engine.index("// A cheap necessary condition"):]
    marker="    // Spend a bounded prefix"
    engine=replace(engine,marker,"""    if let Some(answer)=crate::wraps::collapse(&rules.step,&state,left) {
        work.polynomial=left;
        work.proofs=1;
        work.strategy=44;
        return Ok(Answer{state:answer,work})
    }
"""+marker)
    # Limit costly repeated failed fits if a projected search is available.
    # Either trigger changes only how much evidence is sought. The actual
    # skips still require a full polynomial or control proof.
    marker="    let mut leaps = 0usize;"
    engine=replace(engine,marker,marker+"\n    let probe=left>=200_000 && projected::mask(&rules.step).is_some();")
    marker="            if left < 16 || work.proofs >= 32 || leaps >= 24 {"
    engine=replace(engine,marker,"""            if probe && leaps==0 && work.proofs>=6 { continue; }
"""+marker)
    marker="            if d == 64 && work.concrete == 64"
    engine=replace(engine,marker,"""            if probe && d==2048 && left>=200_000 && leaps==0 {
                cap=work.concrete;
            }
"""+marker)
    Path(env["RANGE_DRIVER"]).write_text(engine)

    code=Path(env["SHARED_COMPILER"]).read_text()
    code=code[:code.index("    fn apply(&mut self, rule:")]+"}\n"
    code=replace(code,"use crate::reader::{Expr, Rule, Rules, Stmt};",
                 "use crate::reader::{Expr, Rule, Stmt};")
    code=replace(code,'type Entry = unsafe extern "C" fn(*mut i64, i64, i64) -> i64;', '')
    Path(env["SHARED_COMPILER"]).write_text(code)

    # Byte inputs add one read-only argument with bounds [0,255]. As for
    # range loops, replace only loop parameters having proved bounds.
    jit=(BYTES/"jit.rs").read_text()
    jit=replace(jit,"        let mut env: Env = scan","""        let limits=crate::invariants::infer_bytes(&scan.step,&scan.initial);
        let mut env: Env = scan""")
    jit=replace(jit,".zip(fields.iter().copied().map(Num::unknown))",
                """.zip(fields.iter().zip(limits).map(|(&id, (lo,hi))|
                    if lo==hi {writer.const64(lo)} else {Num{id,lo,hi}}))""")
    stream=directory/"stream.rs"
    stream.write_text(jit)
    env["BYTE_JIT"]=str(stream)

    tables=Path(env["BYTE_TABLES"]).read_text()
    marker="    let label=if reset.is_some() {"
    tables=replace(tables,marker,"""    let gaps=if shortcut.is_none() && reset.is_none() {
        crate::gaps::collect(data,&next,&weights,sums.len())
    } else {None};
    let label=if gaps.is_some() {
        "gap"
    } else if reset.is_some() {""")
    tables=replace(tables,"shortcut.or(reset).unwrap_or_else(",
                   "shortcut.or(reset).or(gaps).unwrap_or_else(")
    Path(env["BYTE_TABLES"]).write_text(tables)

    projection=directory/"projection.rs"
    original=(BASE/"skips/projected.rs").read_text()
    projection.write_text(original.replace("//!","//"))
    env["PROJECTION"]=str(projection)
    return env


def build(target,dest,kind,existing):
    if sys.platform not in ("linux","darwin"):
        raise ValueError("use macOS or Linux")
    if not existing:
        run(["cargo","build","--locked","--release","--lib","--manifest-path",
             CORE/"Cargo.toml","--target-dir",target],check=True)
    dest.mkdir(exist_ok=True,parents=True)
    name={"command":"firststep","module":"firststep.abi3.so","test":"tests"}[kind]
    out=dest/name
    if out.exists() or out.is_symlink():
        raise ValueError("choose a fresh output")
    release=target/"release"
    libraries=sorted(release.rglob("*.rlib"))
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        env=interfaces(root)
        rust=["rustc","--edition=2021","--crate-name","firststep","-Dwarnings",
              "-C","opt-level=3","-C","strip=symbols",
              "--remap-path-prefix="+tmp+"=pieces","--remap-path-prefix="+str(BASE.parent)+"=workspace",
              "--remap-path-prefix="+str(Path.home())+"=home"]
        if sys.platform=="darwin" and os.uname().machine=="arm64":
            env["MACOSX_DEPLOYMENT_TARGET"]="11.0"
        if kind=="module":
            if sys.implementation.name!="cpython" or sys.version_info<(3,10) or sysconfig.get_config_var("Py_GIL_DISABLED"):
                raise ValueError("use a GIL-enabled CPython 3.10+ build")
            obj=root/"binding.o"
            cc=split(os.environ.get("CC","cc"))
            run([*cc,"-std=c11","-fPIC","-O3","-Wall","-Wextra","-Werror","-isystem",
                 sysconfig.get_path("include"),"-DPyInit_firststep=firststep_module_init",
                 "-c",BASE/"binding.c","-o",obj],check=True,env=env)
            rust+=["--crate-type=cdylib","-C","link-arg="+str(obj)]
            if sys.platform=="darwin":
                rust+=["-C","link-arg=-Wl,-undefined,dynamic_lookup",
                       "-C","link-arg=-Wl,-install_name,@rpath/firststep.abi3.so"]
            else:
                rust+=["-C","link-arg=-Wl,-Bsymbolic-functions"]
        elif kind=="test":
            rust+=["--test","-C","overflow-checks=yes"]
        else:
            rust+=["--cfg","command"]
        for k in run_path(str(BYTES/"build.py"))["NEEDED"]:
            if k=="stepfast":
                continue
            paths=[p for p in libraries if p.name.startswith("lib"+k+"-")]
            if len(paths)!=1:
                raise ValueError("expected a single compiled "+k+" dependency")
            rust+=["--extern",f"{k}={paths[0]}"]
        for parent in sorted({p.parent for p in libraries if p.parent!=release}):
            rust+=["-L","dependency="+str(parent)]
        run([*rust,"lib.rs","-o",out],env=env,cwd=HERE,check=True)
    if sys.platform=="darwin":
        run(["codesign","--verify","--strict",out],check=True)
    print(out)
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("target",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("kind",choices=("module","command","test"))
    p.add_argument("--existing",action="store_true")
    a=p.parse_args()
    build(a.target.resolve(),a.dest.resolve(),a.kind,a.existing)
