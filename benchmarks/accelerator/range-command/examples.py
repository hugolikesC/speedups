"""Check the standalone executable on local deterministic examples."""
from pathlib import Path
import json
import subprocess
import sys


def cases():
    n=10**12
    yield "windows","sum(1 for i in range(n) for j in range(i+1))",{"n":n},n*(n+1)//2
    yield "stair","sum((i-j+1)*c for i in range(n) for j in range(i+1))",{"n":4,"c":3},60
    yield "two","sum(1 for i in range(n) for j in range(n) for k in range(i+j))",{"n":n},n*n*(n-1)
    yield "wide","sum(i*i*i for i in range(n))",{"n":n},(n*(n-1)//2)**2
    yield "empty","sum(7 for j in range(n) for i in range(0))",{"n":n},0
    yield "signed","sum(scale*i+1 for i in range(6))",{"scale":-2},-24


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
    for bad in (b'{"n":-4}', b'{"n":9,"n":8}', b'{"n":2.5}', b'{"n":null}'):
        x=subprocess.run([binary,"sum(i for i in range(n))","-"],input=bad,capture_output=True,timeout=20)
        assert x.returncode!=0 and x.stderr and not x.stdout
    print("Six exact answers and four invalid inputs checked")


if __name__=="__main__":
    check(Path(sys.argv[1]).absolute())
