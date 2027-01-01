"""Run the same CPython 3.15 panel with subprocess ready on both sides."""
from argparse import ArgumentParser
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import study as s

# The original source and path constants were resolved at import. Only
# the child driver changes. Pin both drivers, this file and the extra plan.
s.HERE=HERE
s.SOURCES=s.SOURCES+[HERE/p for p in ("request.py","repeat.py","PLAN.md")]

if __name__=="__main__":
    if not __debug__ or sys.version_info[:2]!=(3,15) or os.environ.get("LC_ALL")!="C":
        raise RuntimeError("use CPython 3.15 with assertions and LC_ALL=C")
    cli=ArgumentParser(description=__doc__)
    for name in ("folder","engine","destination"):
        cli.add_argument(name,type=Path)
    cli.add_argument("turn",type=int,choices=(1,2))
    a=cli.parse_args()
    print(s.collect(a.folder.resolve(),a.engine.resolve(),a.destination.resolve(),a.turn))
