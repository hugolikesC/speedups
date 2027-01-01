"""Check the single-launch packet with files, pipes and failed batches."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

ROWS=(
    ('["sum","sum(x[0]*y[1] for x in a for y in b if x[1]==y[0])",'
     '{"a":[[2,3,0,0],[5,3,0,0]],"b":[[3,9,0,0],[3,-1,0,0]]}]', "56"),
    ('["ranges","sum(i+j for i in range(n) for j in range(i+1))",{"n":4}]', "30"),
    ('["step","",[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]]', "[15,40]"),
    ('["walk","",[[1,2,1],[7,-2,5],[[0,0],[0,7],[2,1000000000000000]]]]',
     "[[0,0],[1,16],[2,1500000000000000]]"),
    ('["curve","",[12,["if","<",0,1,-10,["*",2,"x"],25]]]', "140"),
    ('["rounded","",[5,1,13,5,[0,0,10,0,2,0,0,0,0,0]]]', "188"),
    ('["grid","",[8,8,[[1,1,7]],[0,0,0,0,1,0,0,0,0,0]]]', "126"),
    ('["paired","",[1000000000000000,[1,0,2],">",[1,-1,2],'
     '[1,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0]]]', "500000000000000"),
    ('["ranges","sum(1 for i in range(n) for j in range(i+1))",{"n":1000000000000}]',
     "500000000000500000000000"),
    ('["step","",[[5],[[[1,1000000]]],1000000000000000]]', "[1000000000000000000005]"),
    ('["walk","",[[0],[-1000000],[[0,1000000000000000],[0,1]]]]',
     "[[0,-1000000000000000000000],[0,-1000000]]"),
    ('["sum","sum(x[0] for x in stock)",{"stock":[]}]', "0")
)


FORMULAS=(
    ('["formula","sum(x*x if x<cut else x+2 for x in range(n))",{"n":5,"cut":3}]',"16"),
    ('["formula","sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))",'
     '{"n":5,"items":9,"box":5,"price":10,"rise":2}]',"188"),
    ('["formula","sum(1 for x in range(n) if x//2 > (x-1)//2)",'
     '{"n":1000000000000000}]',"500000000000000"),
    ('["formula","sum(x*y for x in range(n) for y in range(h) if x+y<=limit)",'
     '{"n":8,"h":8,"limit":7}]',"126"),
)


def files():
    for name,rows in (("mixed",ROWS[:8]+FORMULAS[:1]),("wide",ROWS[8:]),
                      ("formula",FORMULAS),("full",(ROWS+FORMULAS)*8)):
        for index,ext in enumerate(("jsonl","txt")):
            yield name+"."+ext,"".join(row[index]+"\n" for row in rows).encode("ascii")


def check(binary):
    if not __debug__:
        raise RuntimeError("enable assertions")
    assert subprocess.check_output([binary,"--version"])==b"Speedups Packet 1.3.0\n"
    fixtures=dict(files())
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name in ("mixed","wide","formula","full"):
            raw=fixtures[name+".jsonl"]
            want=fixtures[name+".txt"]
            path=root/(name+".jsonl")
            path.write_bytes(raw)
            for arg,src in ((path,b""),("-",raw),("-",raw[:-1]),("-",raw.replace(b"\n",b"\r\n"))):
                p=subprocess.run([binary,arg],input=src,capture_output=True,timeout=30)
                assert (p.returncode,p.stdout,p.stderr)==(0,want,b""),(name,p)
    for extra in (b'["formula","sum(x for x in range(n))",{"n":4,"n":5}]',
                  b'["formula","sum(x//0 for x in range(n))",{"n":5}]',b"\n",b"[]",b'["step",null,[[1],[[[1,0]]],2]]',b'["walk","",[[0],[1],[[0,-1]]]]',
                  b'["ranges","bad",{}]',b'["curve","",[0,["if","<",1,2,3,1,1000001]]]',
                  b'["rounded","",[0,1,1,0,[0,0,0,0,0,0,0,0,0,0]]]',
                  b'["paired","",[2,[1,2,0],">",[1,0,1],[],[]]]',
                  b'["grid","",[3,3,[[1,1,1.5]],[1,0,0,0,0,0,0,0,0,0]]]',fixtures["full.jsonl"]):
        p=subprocess.run([binary,"-"],input=fixtures["mixed.jsonl"]+extra,capture_output=True,timeout=30)
        assert p.returncode and p.stderr and not p.stdout
    print("Passed 16 mixed input checks and 12 late error checks")


if __name__=="__main__":
    check(Path(sys.argv[1]).absolute())
