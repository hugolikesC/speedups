"""Cross-check workflow transitions, costs and outputs."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def main(opts):
    def names(folder):
        return [k for k in ref.NAMES if not opts.partial or (HERE/folder/k).is_dir()]

    candidates={k:ref.load("python",k).solve for k in names("python")}
    def compare(case,args,answer):
        assert ref.typed(answer)
        for k,fn in candidates.items():
            try:
                actual=fn(*args)
                assert ref.typed(actual) and actual==answer
            except Exception as exc:
                raise RuntimeError((case,k)) from exc

    rng=Random(501730)
    for i in range(410):
        n=1+i%127
        nxt=tuple(rng.randrange(n) for _ in range(n))
        cost=tuple(rng.randint(-10**6,10**6) for _ in range(n))
        times=(0,1,n-1,n,n+1,10**15-1,10**15,rng.randrange(10**15))
        q=tuple((rng.randrange(n),rng.choice(times)) for _ in range(i%45))
        args=nxt,cost,q+q[:2]
        ref.validate(*args)
        a=ref.oracle(*args)
        assert a==ref.orbit(*args)
        compare(i,args,a)
    print(len(candidates),"candidates passed 410 synthetic checks",flush=True)
    if opts.extra:
        for k in names("challenges"):
            examples=list(ref.load("challenges",k).cases())
            assert len(examples)==len(set(r[0] for r in examples))==8
            for label,nxt,cost,queries,ans in examples:
                args=nxt,cost,queries
                ref.validate(*args)
                assert ref.typed(ans) and ans==ref.oracle(*args)==ref.orbit(*args)
                compare((k,label),args,ans)
        print("Stress inputs passed",flush=True)
    for k in names(opts.folder):
        app=ref.load(opts.folder,k)
        expert=ref.load("specialists",k) if (opts.extra and opts.folder=="applications"
                                               and k in names("specialists")) else None
        for n,m in ((1,0),(3,5),(270,73),(1973,17)):
            seed=510093+ref.NAMES.index(k)
            state=None
            for h in (0,31,10**15):
                args=app.generate(seed,n,m,h)
                assert args==app.generate(seed,n,m,h) and type(args) is tuple
                ref.validate(*args)
                nxt,cost,queries=args
                assert (len(nxt),len(queries))==(n,m) and (not m or queries[0][1]==h)
                assert all(h//2<=t<=h for _,t in queries)
                st=nxt,cost,tuple(x for x,_ in queries)
                assert state is None or state==st,(k,h)
                state=st
                ans=ref.oracle(*args)
                assert ans==ref.orbit(*args)
                if h<=31:
                    a=app.direct(*args)
                    assert ref.typed(a) and ans==a
                if expert:
                    a=expert.solve(*args)
                    assert ref.typed(a) and ans==a
                compare((k,n,m,h),args,ans)
        print(opts.folder,k,"passed",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--partial",action="store_true")
    p.add_argument("--extra",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    main(p.parse_args())
