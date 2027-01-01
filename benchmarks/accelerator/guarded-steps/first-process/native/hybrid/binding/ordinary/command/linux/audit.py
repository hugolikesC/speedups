"""Verify all first-use results against the original schedule and the Mac observations."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent


def correspondence():
    count = 0
    for turn in (1,2):
        rel = f"measurements/pass-{turn}.jsonl"
        a,b = [list(map(json.loads,(p/rel).read_bytes().splitlines())) for p in (PARENT,HERE)]
        assert len(a)==len(b)==73
        h,k = a[0],b[0]
        assert h["turn"]==k["turn"]==turn
        assert (h["system"],h["cpu"])==("Darwin","arm64")
        assert (k["system"],k["cpu"])==("Linux","aarch64")
        assert h["sources"]==k["sources"]
        assert a[1:25]==b[1:25]
        for x,y in zip(a[25:],b[25:]):
            assert x[:-1]==y[:-1] and len(x[-1])==len(y[-1])==24
            count += len(x[-1])
    assert count==2304
    print("Matched 2,304 method positions across platforms.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("write","verify","tables"))
    parser.add_argument("--command",type=Path)
    opt=parser.parse_args()
    a=run_path(str(PARENT/"audit.py"))
    correspondence()
    a["check"](PARENT,"tables",None)
    a["check"](HERE,opt.mode,opt.command.resolve() if opt.command else None)
