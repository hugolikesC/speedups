"""Check the four commands in an extracted release or a source checkout."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

CASES=(
    ("orders","sum","sum(x[0]*y[1] for x in a for y in b if x[1]==y[0])",
     '{"a":[[2,3,0,0],[5,3,0,0],[7,1,0,0]],"b":[[3,9,0,0],[3,-1,0,0]]}',"56"),
    ("empty","sum","sum(a[2]+b[0] for a in stock for b in units)",
     '{"stock":[],"units":[[1,0,0,0]]}',"0"),
    ("stair","ranges","sum(i+j for i in range(n) for j in range(i+1))",'{"n":4}',"30"),
    ("windows","ranges","sum(1 for i in range(n) for j in range(i+1))",
     '{"n":1000000000000}',"500000000000500000000000"),
    ("shifts","step","","[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]","[15,40]"),
    ("stock","step","","[[5],[[[1,1000000]]],1000000000000000]","[1000000000000000000005]"),
    ("route","walk","","[[1,2,1],[7,-2,5],[[0,0],[0,7],[2,1000000000000000]]]",
     "[[0,0],[1,16],[2,1500000000000000]]"),
    ("returns","walk","","[[0],[-1000000],[[0,1000000000000000],[0,1]]]",
     "[[0,-1000000000000000000000],[0,-1000000]]")
)


def files():
    for name,_,source,payload,_ in CASES:
        if source:
            yield name+".txt",(source+"\n").encode("ascii")
        yield name+".json",(payload+"\n").encode("ascii")


def check(binary):
    if not __debug__:
        raise RuntimeError("enable assertions")
    version=subprocess.check_output([binary,"--version"])
    assert version==b"Speedups First 1.0.0\n"
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for file,data in files():
            (root/file).write_bytes(data)
        for name,kind,source,_,expected in CASES:
            path=root/(name+".json")
            args=[binary,kind]
            if source:
                args.append((root/(name+".txt")).read_text().strip())
            for item in ("-",path):
                p=subprocess.run([*args,item],input=path.read_bytes() if item=="-" else b"",
                                 capture_output=True,timeout=20)
                assert (p.returncode,p.stdout,p.stderr)==(0,(expected+"\n").encode(),b""), (name,p)
    for args,raw in ((["sum","sum(x[0] for x in a)","-"],b'{"a":[[0,0,0]]}'),
                     (["ranges","sum(i for i in range(n))","-"],b'{"n":2.0}'),
                     (["step","-"],b"[[1],[[[1,0]]],-1]"),
                     (["walk","-"],b"[[1],[0],[[0,1]]]"),
                     (["other","-"],b"[]"),([],b"[]")):
        p=subprocess.run([binary,*args],input=raw,capture_output=True,timeout=20)
        assert p.returncode and p.stderr and not p.stdout,args
    print("Passed 8 examples by file and standard input and 6 rejection tests")


if __name__=="__main__":
    check(Path(sys.argv[1]).absolute())
