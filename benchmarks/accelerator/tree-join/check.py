"""Cross-check exact inner joins against exhaustive products and SQLite."""
import random
import os
import sys
from math import prod
import argparse

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import reference as ref


def tiny(seed):
    gen=random.Random(seed)
    count=gen.randint(1,6)
    edges=tuple((gen.randrange(c),gen.randrange(1,4),gen.randrange(1,4))
                for c in range(1,count))
    keys=(-2,-1,0,0,1) if seed%2 else (0,1)
    tables=[]
    for t in range(count):
        n=gen.randint(0 if seed%9==0 else 1,5)
        pool=tuple((gen.randint(-4,4),*gen.choices(keys,k=3)) for _ in range(n))
        tables.append(tuple(gen.choices(pool,k=n)) if n else ())
    return tuple(tables),edges,gen.randint(1,3)


def cases(challenges):
    for seed in range(450):
        yield str(seed),tiny(seed)
    if challenges:
        for name in ref.ALL:
            seen=set()
            for label,tables,edges,group in ref.load("challenges",name).cases():
                assert label not in seen
                seen.add(label)
                yield name+"/"+label,(tables,edges,group)
            assert len(seen)==8,name


def check(extra):
    methods=[(k,ref.load("python",k).solve) for k in ref.PYTHON]
    statements=[(k,ref.load("sql",k).query) for k in ref.SQL]
    cases_checked=0
    for label,args in cases(extra):
        tables,edges,group=args
        ref.validate(*args)
        assert prod(max(1,len(t)) for t in tables) <= 20000, label
        assert ref.integer_bound(tables)<2**63, label
        truth=ref.brute(*args)
        assert ref.oracle(*args)[0] == truth, label
        for code,solve in methods:
            out=solve(*args)
            ref.answer_types(out)
            assert out==truth,(label,code,out,truth)
        for code,query in statements:
            ans=ref.sql_answer(query,*args)
            ref.answer_types(ans)
            assert ans==truth,(label,code,ans,truth)
        cases_checked+=1
    print(cases_checked,"complete comparisons with exhaustive enumeration on all Python and SQL implementations.",flush=True)
    tables=(((2,1,0,-1),)*128,)*12
    edges=tuple((0,1,1) for _ in tables[1:])
    big=((1,128**12,256**12),)
    for code,solve in methods:
        assert solve(tables,edges,1)==big,code
    print("All 12 Python programs matched a 2^84 fanout.",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--extra",action="store_true")
    check(args.parse_args().extra)
