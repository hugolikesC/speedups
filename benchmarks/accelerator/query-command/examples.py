"""Check the standalone executable on local deterministic examples."""
from pathlib import Path
import json
import subprocess
import sys


def cases():
    def one(a):
        return [[x,0,0,0] for x in a]

    yield ("price", "sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])",
           {"orders":[[2,7,0,6],[3,8,0,9]], "offers":[[1,6,100,0],[2,10,150,0]]}, 950)
    yield ("duplicates", "sum(x[0] for x in left for y in right if y[0]==x[0])",
           {"left":one([6,6,-8,11]),"right":one([-8,-8,6])}, -4)
    yield ("difference", "sum(a[0]-b[0] for a in A for b in B if a[0]!=b[0])",
           {"A":one([-2,2,4]),"B":one([-2,5])}, -1)
    yield ("independent", "sum((a[0]*b[0] + c[0])*d[0] for a in A for b in B for c in C for d in D)",
           {"A":one([2]*96),"B":one([3]*96),"C":one([1]*96),"D":one([4]*96)}, 28*96**4)
    yield ("wide", "sum("+"*".join(["r[0]"]*11)+" for r in records)",
           {"records":one([1000000,-999999])}, 1000000**11-999999**11)
    yield ("empty", "sum(x[0]*y[0] for x in things for y in prices if x[0]==y[0])",
           {"things":[], "prices":one([1])},0)


def files():
    for name,source,data,expected in cases():
        yield name+".json",json.dumps(data,separators=(",",":")).encode("ascii")+b"\n"
        yield name+".txt",source.encode("ascii")+b"\n"
        yield name+".out",(str(expected)+"\n").encode("ascii")


def check(binary):
    if not __debug__:
        raise RuntimeError("enable assertions")
    root=Path(__file__).resolve().parent/"examples"
    generated=dict(files())
    for name,source,_,expected in cases():
        if root.is_dir():
            for ext in ("txt","out","json"):
                key=name+"."+ext
                assert (root/key).read_bytes()==generated[key]
        modes=[("-",generated[name+".json"])]
        if root.is_dir():
            modes.append((root/(name+".json"),b""))
        for path,raw in modes:
            x=subprocess.run([binary,source,path],input=raw,capture_output=True,timeout=20)
            assert x.returncode==0 and not x.stderr and x.stdout==generated[name+".out"],(name,x)
    for bad in (b'{"a":[[1,2,3]]}', b'{"a":[],"a":[]}', b'{"a":[[1,2,3,1000001]]}', b'{"a":[[null,1,2,3]]}'):
        x=subprocess.run([binary,"sum(r[0] for r in a)","-"],input=bad,capture_output=True,timeout=20)
        assert x.returncode!=0 and x.stderr and not x.stdout
    print("Six exact answers and four invalid inputs checked")


if __name__=="__main__":
    check(Path(sys.argv[1]).absolute())
