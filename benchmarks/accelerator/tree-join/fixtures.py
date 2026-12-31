"""Validate generators and compare every native method with the Python oracle."""
import argparse
from pathlib import Path
import os
import struct
import subprocess
import sys
from tempfile import TemporaryFile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import reference as ref
import wire
import check


def application_cases(folder):
    for i, name in enumerate(ref.APPS):
        gen=ref.load(folder,name).generate
        for seed,n in ((65731+i,1),(47671+i,21),(58031+i,1024),(75031+i,8192)):
            args = gen(seed,n)
            if args != gen(seed,n):
                raise ValueError(("unstable",name))
            yield f"{name}-{n}",args


def framed(out, args, answer):
    raw=wire.pack(*args)
    expected=wire.encode(answer)
    assert wire.unpack(raw)==args and wire.decode(expected)==answer
    out.write(struct.pack("<II",len(raw),len(expected)))
    out.write(raw)
    out.write(expected)


def verify(native,folder):
    methods=[(name,ref.load("python",name).solve) for name in ref.PYTHON]
    queries=[(name,ref.load("sql",name).query) for name in ref.SQL]
    with TemporaryFile() as frames:
        for label, args in check.cases(True):
            answer=ref.brute(*args)
            framed(frames,args,answer)
        for n in range(2,13):
            for sign in (-1,0,1):
                tables=(((sign*2,-1,1,0),)*128,)*n
                edges=tuple(((i-1)//2,1,1) for i in range(1,n))
                framed(frames,(tables,edges,2),((1,128**n,(sign*256)**n),))
        for name,args in application_cases(folder):
            ref.validate(*args)
            expected,peak=ref.oracle(*args)
            ref.answer_types(expected)
            assert ref.integer_bound(args[0])<=2**120,name
            for k,f in methods:
                ans=f(*args)
                ref.answer_types(ans)
                assert ans==expected,(name,k)
            if name.endswith("-1") or name.endswith("-21"):
                assert peak<2**63,name
                for k,f in queries:
                    ans=ref.sql_answer(f,*args)
                    ref.answer_types(ans)
                    assert ans==expected,(name,k)
            framed(frames,args,expected)
            print(name,len(args[0]),sum(map(len,args[0])),len(expected),sum(x[1] for x in expected),peak,flush=True)
        frames.write(bytes(8))
        frames.seek(0)
        subprocess.run([native.resolve(),"--verify"],stdin=frames,check=True,timeout=120)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("native",type=Path)
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    args=p.parse_args()
    verify(args.native,args.folder)
