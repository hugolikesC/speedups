"""Independent controls and invalid jobs, including failure late in a packet."""
from pathlib import Path
import runpy
from subprocess import PIPE,run
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from planning import load,SEEDS
from expressions import NAMES,canonical
from speedups.formula import sum_formula

GOOD=b'["formula","sum(1 for x in range(n))",{"n":4}]\n'


def rejected():
    for i,key in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"invalid"/key/"cases.py"))["cases"]
        for seed in (688729+i,836615+i):
            rows=list(make(seed))
            assert rows==list(make(seed)) and 12<=len(rows)<=24,(key,seed,len(rows))
            assert len({canonical(row) for row in rows})==len(rows),(key,seed)
            for j,(src,params) in enumerate(rows):
                yield (key,seed,j),canonical(["formula",src,params])+b"\n"


def rejects(packet):
    bad=[]
    count=0
    for label,row in rejected():
        out=run([packet,"-"],input=GOOD+row,stdout=PIPE,stderr=PIPE,timeout=10)
        if out.returncode!=1 or out.stdout or not out.stderr.startswith(b"speedups-packet: line 2:"):
            bad.append((label,row[:210],out.returncode,out.stdout[:80],out.stderr[:90]))
        count+=1
    for item in bad[:10]:
        print("Unexpected decision",item)
    assert not bad,len(bad)
    print("Rejected",count,"invalid requests after a valid one without partial output",flush=True)


def controls(expert):
    count=0
    with TemporaryDirectory() as temp:
        path=Path(temp)/"input"
        for i,key in enumerate(NAMES):
            app,f=load(key)
            for seed in (0,938,i+17,*SEEDS):
                sizes=[(0,0),(1,1),(5,0),(13,9),(47,53),(731,17)]
                if seed in SEEDS:
                    sizes+=([(8,480),(200000,480),(1000000,1200)] if i<18 else
                            [(3,4),(640,480),(1600,1200)])
                for n,h in sizes:
                    source,params=app["generate"](seed+i,n,h)
                    path.write_bytes(canonical(["formula",source,params])+b"\n")
                    want=f(params)
                    assert want==sum_formula(source,params)
                    if n<=731:
                        assert want==app["direct"](params)
                    out=run([expert,key,path],stdout=PIPE,stderr=PIPE,timeout=10)
                    assert out.returncode==0 and not out.stderr and out.stdout==f"{want}\n".encode(),(key,seed,n,h,out)
                    count+=1
    print("Checked",count,"compiled answers, including benchmark inputs",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    base=Path(sys.argv[1]).resolve()
    controls(base/"expert")
    rejects(base/"speedups-packet")
