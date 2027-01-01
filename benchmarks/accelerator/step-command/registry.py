"""Assemble the fixed Go package registry for the developer comparison."""
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import cases
names=[k for k in cases.ALL if (root/"engines"/k/"candidate.go").is_file()]
if not names or (len(names)!=24 and sys.argv[1:]!=["--partial"]):
    raise SystemExit("missing engines")
out=["package main","", "import ("]+[f'engine{k} "speedups.local/steps/engines/{k}"' for k in names]+[")",""]
for codes,key,func,sig in ((cases.BIG,"exact","Advance","complete"),(cases.TRY,"fast","Try","checked")):
    out.append("var "+key+" = map[string]"+sig+"{")
    out.extend(f'"{k}": engine{k}.{func},' for k in names if k in codes)
    out+=["}",""]
path=root/"cmd"/"trial"/"registry.go"
raw=subprocess.check_output(["gofmt"],input="\n".join(out).encode())
path.write_bytes(raw)
