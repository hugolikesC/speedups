"""Build the byte scanner using the checked in, locked Cranelift dependency set."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import os

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"first-process/native"
BASE = NATIVE/"hybrid"
NEEDED = ("stepfast","cranelift_codegen","cranelift_frontend","cranelift_module",
          "cranelift_jit","cranelift_native")


def build(target, existing=False, test=False, output=None):
    if not existing:
        run(["cargo","build","--locked","--release","--lib","--manifest-path",
             BASE/"Cargo.toml","--target-dir",target],check=True)
    profile=target/"release"
    deps=sorted(profile.rglob("*.rlib"))
    output=output or profile/("bytestep-tests" if test else "bytestep")
    cmd=["rustc","--edition=2021","-Dwarnings","-C","opt-level=3","-C","strip=symbols",
         "--remap-path-prefix="+str(HERE)+"=bytes","--remap-path-prefix="+str(Path.home())+"=home"]
    for k in NEEDED:
        if k=="stepfast":
            path=profile/"libstepfast.rlib"
        else:
            opts=[p for p in deps if p.name.startswith("lib"+k+"-")]
            if len(opts)!=1:
                raise ValueError("use a clean build with one "+k+" dependency")
            path=opts[0]
        cmd+=["--extern",f"{k}={path}"]
    for p in sorted({p.parent for p in deps if p.parent!=profile}):
        cmd+=["-L","dependency="+str(p)]
    if test:
        cmd+=["--test"]
    # Share the original expression emitter. Inner module comments cannot
    # appear in include! and its original loop driver is not linked here.
    text=(NATIVE/"compiler.rs").read_text(encoding="utf-8")
    head,sep,_=text.partition("\npub struct Compiled {")
    if not sep:
        raise ValueError("missing emitter")
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"emit.rs"
        path.write_text(head.replace("//!","//"),encoding="utf-8")
        env=dict(os.environ,BYTE_EMITTER=str(path))
        run([*cmd,"--remap-path-prefix="+tmp+"=emitter","main.rs","-o",output],
            cwd=HERE,env=env,check=True)
    return output


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("target",type=Path)
    p.add_argument("--existing",action="store_true")
    p.add_argument("--test",action="store_true")
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    print(build(args.target.resolve(),args.existing,args.test,
                args.output.resolve() if args.output else None))
