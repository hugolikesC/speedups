"""Build Packet and the measured controls in a clean temporary module."""
from argparse import ArgumentParser
from hashlib import sha256
import os
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[2]/"first-command"


def command(cwd,dest,entry):
    env=dict(os.environ,CGO_ENABLED="0",GOTOOLCHAIN="local",GOPROXY="off")
    run(["go","vet",entry],cwd=cwd,env=env,check=True)
    run(["go","build","-trimpath","-buildvcs=false","-ldflags=-s -w","-o",
         str(dest.resolve()),entry],cwd=cwd,env=env,check=True)
    print(dest.name,sha256(dest.read_bytes()).hexdigest(),dest.stat().st_size,flush=True)


def build(dest):
    dest.mkdir(parents=True,exist_ok=True)
    command(SOURCE,dest/"speedups-packet","./cmd/formula")
    command(SOURCE,dest/"original","./cmd/expanded")
    with TemporaryDirectory() as name:
        base=Path(name)
        (base/"go.mod").write_text("module speedups.local/first\n\ngo 1.23.0\n",encoding="ascii")
        for folder in ("formula","region","rounded","edge"):
            (base/folder).mkdir()
            for src in (SOURCE/folder).glob("*.go"):
                if not src.name.endswith("_test.go"):
                    copyfile(src,base/folder/src.name)
        files=list((HERE.parent/"compiled").glob("expert_*.go"))
        assert len(files)==24
        spec=(HERE/"expert/main.go").read_text()
        for kind in ("expert","memory"):
            out=base/kind
            out.mkdir()
            for src in files:
                copyfile(src,out/src.name)
            copyfile(HERE/kind/"main.go",out/"main.go")
            if kind=="memory":
                table="package main\nimport \"math/big\"\n\n"+spec[spec.index("var experts"):]
                (out/"map.go").write_text(table)
            command(base,dest/kind,"./"+kind)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    build(p.parse_args().dest)
