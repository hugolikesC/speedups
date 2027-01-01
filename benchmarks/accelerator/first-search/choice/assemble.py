"""Build checked comparison programs from the frozen matching sources."""
from argparse import ArgumentParser
from pathlib import Path
import os
from shutil import copyfile
import sys
from subprocess import run
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from decision import select, RULES

NAMES=("Choice","Stride","Trie","Pairs","Simple","Prior")
SOURCE={"stride.go":"further/solvers/scan_G.go","trie.go":"solvers/match_BH.go",
        "pairs.go":"solvers/match_AE.go","prior.go":"solvers/match_BY.go"}


def make_source(key):
    text=(HERE/"solvers/bench.go").read_text()
    base=text[text.index("func simple("):text.index("var rules =")]
    if key in RULES[:4]:
        name=("simple","fixed0","fixed1","fixed2")[RULES.index(key)]
        body="package main\n"
    else:
        name="choose"+key
        body=(HERE/"solvers"/f"choose_{key}.go").read_text()
    src=body+"\n"+base+"""
func chosen(files,words [][]byte) []uint64 {
    switch CHOOSE(files,words) {
    case 0: return scanG(files,words)
    case 1: return matchBH(files,words)
    case 2: return matchAE(files,words)
    default: panic("choice")
    }
}

func threshold(files,words [][]byte) []uint64 {
    if simple(files,words)==1 { return matchBH(files,words) }
    return scanG(files,words)
}
""".replace("CHOOSE(",name+"(")
    return run(["gofmt"],input=src.encode("utf-8"),stdout=-1,check=True).stdout


def build(destination,key):
    old=HERE.parent/"solvers"/"bench.go"
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name,path in SOURCE.items():
            copyfile(HERE.parent/path,d/name)
        (d/"decision.go").write_bytes(make_source(key))
        bench=old.read_text()
        methods="var methods = []operation{chosen,scanG,matchBH,matchAE,threshold,matchBY}\n"
        labels="var labels = []string{"+",".join(f'"{k}"' for k in NAMES)+"}\n"
        body=bench[:bench.index("var methods = ")] + methods + labels + bench[bench.index("type request struct"):]
        (d/"bench.go").write_text(body)
        run(["go","build","-trimpath","-buildvcs=false","-o",str(destination.resolve()),
             *sorted(p.name for p in d.glob("*.go"))],cwd=d,check=True,
            env=dict(os.environ,CGO_ENABLED="0",GOPROXY="off",GOTOOLCHAIN="local"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--selection",type=Path,default=HERE/"measurements")
    args=p.parse_args()
    key=select(args.selection)[0][0]
    print("Building",key,flush=True)
    build(args.output,key)
