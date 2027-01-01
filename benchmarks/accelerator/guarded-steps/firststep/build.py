"""Link one stable-ABI extension for checked integer loops, raw bytes and step rules."""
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
SCANS=HERE.parent/"bytes"
ENGINE=HERE.parent/"first-process/native"
CORE=ENGINE/"hybrid"


def link(target,dest,existing=False):
    if sys.implementation.name!="cpython" or sys.version_info<(3,10) or sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise ValueError("use a GIL-enabled CPython 3.10+ build")
    if sys.platform not in ("darwin","linux"):
        raise ValueError("use macOS or Linux")
    if not existing:
        run(["cargo","build","--locked","--release","--lib","--manifest-path",
             CORE/"Cargo.toml","--target-dir",target],check=True)
    dest.mkdir(parents=True,exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError("choose an empty destination")
    out=dest/"firststep.abi3.so"
    # Use the original emitter and the frozen automatic byte dispatcher.
    compiler=(ENGINE/"compiler.rs").read_text(encoding="utf-8")
    emitter,marker,_=compiler.partition("\npub struct Compiled {")
    source=(SCANS/"main.rs").read_text(encoding="utf-8")
    calc=source[source.index("fn calculate("):source.index("fn answer(")]
    if not marker or not calc.endswith("}\n\n"):
        raise ValueError("unexpected ByteStep source")
    with TemporaryDirectory() as tmp:
        temp=Path(tmp)
        a,b=temp/"emit.rs",temp/"calculate.rs"
        a.write_text(emitter.replace("//!","//"),encoding="utf-8")
        b.write_text(calc,encoding="utf-8")
        env=dict(os.environ,BYTE_EMITTER=str(a),BYTE_CALCULATE=str(b))
        args=["rustc","--edition=2021","--crate-type=cdylib","--crate-name","firststep",
              "-Dwarnings","-C","opt-level=3","-C","strip=symbols",
              "--remap-path-prefix="+str(HERE)+"=firststep","--remap-path-prefix="+tmp+"=sources",
              "--remap-path-prefix="+str(Path.home())+"=home"]
        c=split(os.environ.get("CC","cc"))
        c+=["-std=c11","-fPIC","-Wall","-Wextra","-Werror","-O3","-isystem",
            sysconfig.get_path("include"),"-DPyInit_firststep=firststep_module_init"]
        if sys.platform=="darwin":
            args+=["-C","link-arg=-Wl,-undefined,dynamic_lookup",
                   "-C","link-arg=-Wl,-install_name,@rpath/firststep.abi3.so"]
            if os.uname().machine=="arm64":
                env["MACOSX_DEPLOYMENT_TARGET"]="11.0"
        else:
            args+=["-C","link-arg=-Wl,-Bsymbolic-functions"]
        obj=temp/"binding.o"
        run([*c,"-c",HERE/"binding.c","-o",obj],env=env,check=True)
        args+=["-C","link-arg="+str(obj)]
        release=target/"release"
        deps=sorted(release.rglob("*.rlib"))
        for k in run_path(str(SCANS/"build.py"))["NEEDED"]:
            if k=="stepfast":
                path=release/"libstepfast.rlib"
            else:
                paths=[p for p in deps if p.name.startswith("lib"+k+"-")]
                if len(paths)!=1:
                    raise ValueError("expected a single dependency "+k)
                path=paths[0]
            args+=["--extern",f"{k}={path}"]
        for p in sorted({p.parent for p in deps if p.parent!=release}):
            args+=["-L","dependency="+str(p)]
        run([*args,"lib.rs","-o",out],env=env,cwd=HERE,check=True)
    if sys.platform=="darwin":
        identity=run(["otool","-D",out],capture_output=True,text=True,check=True)
        if "@rpath/firststep.abi3.so" not in identity.stdout.splitlines()[1:]:
            raise ValueError("unexpected module identity")
        run(["codesign","--verify","--strict",out],check=True)
    print(out)
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("target",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--existing",action="store_true")
    a=p.parse_args()
    link(a.target.resolve(),a.dest.resolve(),a.existing)
