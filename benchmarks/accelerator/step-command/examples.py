"""Check the standalone executable on local deterministic examples."""
from pathlib import Path
import json
import subprocess
import sys


def cases():
    steps=[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]]
    yield "shifts",[[10,0],steps,3],[15,40]
    n=10**12
    yield "inventory",[[10,0],steps,2*n],[10+2*n,2*n*n+23*n]
    yield "swap",[[8,-4],[[[0,1,0],[1,0,0]]],10**15-1],[-4,8]
    yield "empty",[[100],[[[-1,3]]],0],[100]
    yield "drift",[[0],[[[1,-1000000]]],10**15],[-10**21]
    yield "doubling",[[1],[[[2,0]]],400],[2**400]


def files():
    for name,data,expected in cases():
        yield name+".json",json.dumps(data,separators=(",",":")).encode("ascii")+b"\n"
        yield name+".out",(json.dumps(expected,separators=(",",":"))+"\n").encode("ascii")


def check(binary):
    if not __debug__:
        raise RuntimeError("enable assertions")
    root=Path(__file__).resolve().parent/"examples"
    generated=dict(files())
    for name,_,expected in cases():
        if root.is_dir():
            for ext in ("out","json"):
                key=name+"."+ext
                assert (root/key).read_bytes()==generated[key]
        modes=[("-",generated[name+".json"])]
        if root.is_dir():
            modes.append((root/(name+".json"),b""))
        for path,raw in modes:
            x=subprocess.run([binary,path],input=raw,capture_output=True,timeout=20)
            assert x.returncode==0 and not x.stderr and x.stdout==generated[name+".out"],(name,x)
    for bad in (b'[[1],[[[1,2]]],-2]', b'[[null],[[[0,9]]],0]', b'[[1],[[[2,0]]],5000]', b'[[1],[[[0]]],1]'):
        x=subprocess.run([binary,"-"],input=bad,capture_output=True,timeout=20)
        assert x.returncode!=0 and x.stderr and not x.stdout
    print("Six exact answers and four invalid inputs checked")


if __name__=="__main__":
    check(Path(sys.argv[1]).absolute())
