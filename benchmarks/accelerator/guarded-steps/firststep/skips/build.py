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


def replace(text,before,after):
    if text.count(before)!=1:
        raise ValueError("unexpected source for "+before)
    return text.replace(before,after)


def interfaces(directory):
    """Keep the originals unchanged and reuse the actual measured driver and ABI."""
    engine=(CORE/"lib.rs").read_text()
    engine=engine[engine.index("use interpreter::Interpreter;"):engine.index("/// Run one rule file")]
    engine=replace(engine,"pub proofs: usize,","pub proofs: usize,\n    pub strategy: i64,")
    marker="    // Spend a bounded prefix"
    engine=replace(engine,marker,"""    if let Some(answer)=floors::collapse(&rules.step,&state,left) {
        work.polynomial=left;
        work.proofs=1;
        work.strategy=4;
        return Ok(Answer{state:answer,work})
    }
"""+marker)
    # Only consult adjacent, validated states from one phase. No work from
    # before a polynomial jump is available to the projected cycle detector.
    marker="            if d == 64 && work.concrete == 64"
    engine=replace(engine,marker,"""            if d>=64 && left>=512 && (d.is_power_of_two() || work.concrete==cap) {
                if let Some(answer)=projected::from_history(&rules.step,&history,left) {
                    work.cycle+=left;
                    work.strategy=6;
                    return Ok(Answer{state:answer,work})
                }
            }
"""+marker)

    tables=(BYTES/"tables.rs").read_text()
    marker="    let label = if shortcut.is_some() {"
    tables=replace(tables,marker,"""    let reset=if shortcut.is_none() {
        crate::reset::collect(data,&next,&weights,sums.len())
    } else {None};
    let label=if reset.is_some() {
        "reset"
    } else if shortcut.is_some() {""")
    tables=replace(tables,"shortcut.unwrap_or_else(","shortcut.or(reset).unwrap_or_else(")
    wrapper=(BASE/"lib.rs").read_text()
    fields=wrapper[wrapper.index("fn record("):wrapper.index("fn evaluate(")]
    bridge=wrapper[wrapper.index("use std::ffi::c_void;"):wrapper.index("fn record(")]
    bridge+=wrapper[wrapper.index("/// # Safety"):]
    bridge=replace(bridge,"type Values = [i64; 24];","")
    pieces={"RANGE_DRIVER":engine,"BYTE_TABLES":tables,"RESULT_FIELDS":fields,
            "PYTHON_BRIDGE":bridge,"SHARED_COMPILER":(NATIVE/"compiler.rs").read_text()}
    env=os.environ.copy()
    for name,content in pieces.items():
        path=directory/(name.lower()+".rs")
        path.write_text(content.replace("//!","//"),encoding="utf-8")
        env[name]=str(path)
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
