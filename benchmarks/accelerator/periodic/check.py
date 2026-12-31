"""Check the repeated-update programs against literal and logarithmic calculations."""
import argparse
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def small_cases(extra):
    rng=Random(713117)
    for i in range(384):
        d=rng.randint(1,8) if i%12 else 16
        steps=rng.randint(1,7) if i%14 else 16
        state=tuple(rng.randint(-19,19) for _ in range(d))
        schedule=tuple(tuple(tuple(rng.choice((0,0,0,-3,-1,1,2)) for _ in range(d+1))
                             for _ in range(d)) for _ in range(steps))
        ticks=rng.choice((0,1,steps-1,steps,steps+1,3*steps,rng.randrange(20,60)))
        yield f"random-{i}",(state,schedule,ticks)
    if extra:
        for k in ref.NAMES:
            seen=set()
            for label,state,steps,ticks in ref.load("challenges",k).cases():
                assert label not in seen and ticks<=255
                seen.add(label)
                yield k+"/"+label,(state,steps,ticks)
            assert len(seen)==8


def long_cases():
    rng=Random(882761)
    for i in range(64):
        d=1+i%16
        state=tuple(rng.randint(-3000,3000) for _ in range(d))
        def rows():
            for k in range(d):
                if i%2:
                    src=rng.randrange(d)
                    row=tuple(rng.choice((0,-1,1)) if j==src else 0 for j in range(d))
                else:
                    row=tuple(rng.randint(-3,3) if j<k else rng.choice((-1,0,1)) if j==k else 0
                              for j in range(d))
                yield row+(rng.randint(-100,100),)
        schedule=tuple(tuple(rows()) for _ in range(rng.randint(1,6)))
        yield f"bounded-{i}",(state,schedule,10**15-i*i)


def check(extra,folder,partial):
    def present(where,k):
        return not partial or (HERE/where/k).is_dir()
    funs={k:ref.load("python",k).advance for k in ref.NAMES if present("python",k)}

    def agree(tag,args,expected):
        for name,f in funs.items():
            try:
                out=f(*args)
                ref.typed(args[0],out)
                assert out==expected,(out,expected)
            except Exception as exc:
                raise RuntimeError((tag,name)) from exc
    n=0
    for tag,args in small_cases(extra):
        ref.validate(*args)
        expected=ref.direct(*args)
        assert ref.oracle(*args)==expected
        agree(tag,args,expected)
        n+=1
    print("Checked",n,"small cases across",len(funs),"candidates",flush=True)
    for tag,args in long_cases():
        ref.validate(*args)
        expected=ref.oracle(*args)
        agree(tag,args,expected)
    print("Checked 64 long cases",flush=True)
    for i,k in enumerate(ref.NAMES):
        if not present(folder,k):
            continue
        app=ref.load(folder,k)
        seed=381733+i
        for ticks in (0,1,13,127,10**15-i):
            args=app.generate(seed,ticks)
            assert type(args) is tuple and args==app.generate(seed,ticks) and args[-1]==ticks
            ref.validate(*args)
            expected=ref.oracle(*args)
            if ticks<=127:
                assert expected==app.direct(*args)==ref.direct(*args)
            agree((k,ticks),args,expected)
        print("Verified",folder,k,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--partial",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    opts=p.parse_args()
    check(opts.extra,opts.folder,opts.partial)
