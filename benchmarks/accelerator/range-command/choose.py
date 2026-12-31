"""Write a reproducible release dispatcher and the separate control registry."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import cases
# cases imports the Python study. Explicitly resolve our sibling screen.
sys.path.insert(0,str(root))
import screen


def format_source(s):
    return subprocess.check_output(["gofmt"],input=s.encode())


def public(choice):
    src=['// Package solver totals nested integer ranges using the selected method.',
         'package solver','','import (','"math/big"',
         'full "speedups.local/ranges/engines/'+choice["exact"]+'"',
         '"speedups.local/ranges/schema"',')','',
         'func Solve(bounds [][]int64, tree *schema.Expr)*big.Int{',
         'return full.Solve(bounds,tree)','}']
    return format_source("\n".join(src))


def control(choice,partial=False):
    full=choice["runner"]
    codes=[k for k in cases.NAMES if not partial or (root/"experts"/k/"specialist.go").is_file()]
    src=['package main','','import (','baseline "speedups.local/ranges/engines/'+full+'"']
    src+=[f'expert{k} "speedups.local/ranges/experts/{k}"' for k in codes]
    src+=[')','','var full=baseline.Solve','','var experts=map[string]specialist{']
    src+=[f'"{k}":expert{k}.Solve,' for k in codes]
    src+=['}']
    return format_source("\n".join(src))


def choose(write):
    selection=screen.selection(screen.read(screen.DEVELOPMENT)[1])
    print(selection)
    for path,raw in [(root/"solver"/"solver.go",public(selection)),
                     (root/"cmd"/"compare"/"registry.go",control(selection))]:
        if write:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        assert path.read_bytes()==raw


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    choose(p.parse_args().write)
