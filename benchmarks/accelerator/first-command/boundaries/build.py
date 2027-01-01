"""Build one isolated set of native candidates with the selected edge operation."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import os
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FOURTH = ROOT/"lattice-sums/quartic/native"
FOLDERS = {"paired":ROOT/"lattice-sums/native","grid":ROOT/"grid-totals/native"}
EDGE = "CJ"


# Omit the study-only build constraint to reproduce the measured source bytes.
def build(kind,target):
    target = target.resolve()
    if target.exists():
        raise FileExistsError(target)
    with TemporaryDirectory() as name:
        work = Path(name)
        (work/"go.mod").write_text("module studies.local/boundaries\n\ngo 1.23.0\n",encoding="ascii")
        folder = FOLDERS[kind]
        files = list((folder/"solvers").glob(kind+"_*.go"))
        assert len(files)==24
        for original in files:
            copyfile(original,work/original.name)
        copyfile(folder/("grid.go" if kind=="grid" else "pair.go"),work/"operation.go")
        (work/"bench.go").write_bytes((HERE/"bench.go").read_bytes().removeprefix(b'//go:build speedups_study\n\n'))
        edge = work/"edge"
        edge.mkdir()
        source = (FOURTH/f"solvers/fourth_{EDGE}.go").read_text()
        assert source.count("package main")==1
        source = source.replace("package main","package edge",1)
        source += """
func Sum(n,a int64,b *big.Int,d int64,c [15]*big.Int) *big.Int {
    return fourth%s(n,a,b,d,c)
}
""" % EDGE
        (edge/"sum.go").write_text(source)
        env = dict(os.environ,GOWORK="off",GOTOOLCHAIN="local",CGO_ENABLED="0",GOPROXY="off",GOMAXPROCS="2")
        subprocess.run(["go","build","-buildvcs=false","-trimpath","-o",str(target),"."],
                       cwd=work,env=env,check=True)
    print("Built",kind,"with",EDGE)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("kind",choices=FOLDERS)
    ap.add_argument("target",type=Path)
    args=ap.parse_args()
    build(args.kind,args.target)
