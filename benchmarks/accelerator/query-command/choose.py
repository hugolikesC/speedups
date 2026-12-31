"""Write a reproducible release dispatcher and the separate control registry."""
from argparse import ArgumentParser
from pathlib import Path
import json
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
    checked=choice["checked"]
    src=['// Package solver computes exact sums with the selected arithmetic methods.',
         'package solver','','import (','"math/big"',
         'full "speedups.local/query/engines/'+choice["exact"]+'"',
         '"speedups.local/query/schema"']
    if checked:
        src.append('small "speedups.local/query/engines/'+checked+'"')
    src+=[')','', 'func Solve(rows [][]schema.Row,edges []schema.Edge,expr *schema.Expr)*big.Int{']
    if checked:
        src.append('if z,ok:=small.Try(rows,edges,expr);ok{return big.NewInt(z)}')
    src+=['return full.Solve(rows,edges,expr)','}']
    return format_source("\n".join(src))


def control(choice,partial=False):
    full=choice["exact"] if choice["checked"] else choice["runner"]
    codes=[k for k in cases.ALL if not partial or (root/"experts"/k/"specialist.go").is_file()]
    src=['package main','','import (','baseline "speedups.local/query/engines/'+full+'"']
    src+=[f'expert{k} "speedups.local/query/experts/{k}"' for k in codes]
    src+=[')','','var full=baseline.Solve','','var experts=map[string]specialist{',
          '"independent":{[]string{"A","B","C","D"},nil},']
    for k in codes:
        names,_,_=cases._parse(cases.workload("corpus",k).SOURCE)
        assert len(names)==2
        pair=",".join(map(json.dumps,names))
        src.append(f'"{k}":{{[]string{{{pair}}},expert{k}.Solve}},')
    src+=['}']
    return format_source("\n".join(src))


def choose(write):
    selection=screen.selection(screen.read(screen.DEVELOPMENT)[1])
    print(selection)
    for path,raw in [(root/"solver"/"solver.go",public(selection)),
                     (root/"cmd"/"compare"/"registry.go",control(selection))]:
        if write:
            path.write_bytes(raw)
        assert path.read_bytes()==raw


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    choose(p.parse_args().write)
