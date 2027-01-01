"""Build the original programs and the incremental command from tracked files."""
from argparse import ArgumentParser
import os
from pathlib import Path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import build

COMMON=("main.go","numbers.go","output.go")
SEARCH=("decision.go","stride.go","pairs.go","trie.go")


def fresh(dest):
    for key in ("writer","speedfind"):
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            copyfile(HERE.parent/"go.mod",d/"go.mod")
            for name in COMMON:
                copyfile(HERE/name,d/name)
            if key=="writer":
                text=(d/"main.go").read_text()
                assert text.count("chosen(files, words)")==1
                (d/"main.go").write_text(text.replace("chosen(files, words)","matchBY(files, words)"))
                copyfile(HERE.parent/"match.go",d/"match.go")
            else:
                for name in SEARCH:
                    copyfile(HERE/name,d/name)
            run(["go","build","-trimpath","-buildvcs=false","-ldflags=-s -w -buildid=",
                 "-o",str(dest.resolve()/key),"."],cwd=d,check=True,
                env=dict(os.environ,CGO_ENABLED="0",GOPROXY="off",GOTOOLCHAIN="local"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    build(args.output,True)
    (args.output/"speedfind").replace(args.output/"original")
    fresh(args.output)
