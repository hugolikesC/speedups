"""Exercise all assignment readers on the accepted domain."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def simple():
    rng=Random(386193)
    for i in range(384):
        n=i%10+1
        names=tuple("s"+str(j) for j in range(n))
        rows=[]
        for j in range(1+i%8):
            a,b,c=(rng.choice(names) for _ in range(3))
            if j%4==0 and n>=2:
                u,v=rng.sample(names,2)
                rows.append(f"{u},{v}={v} + {b}, {u} - {c}")
            elif j%4==1:
                rows.append(f"{a} *= {rng.randrange(-2,3)}")
            elif j%4==2:
                rows.append(f"{a} += ({b} - {c}) * ({rng.randrange(-4,5)} + 2)")
            else:
                rows.append(f"{a} = {b} - 3*{c} + {rng.randrange(10)}")
        yield names,"\n".join(rows)


def run(opts):
    def present(folder):
        return [k for k in ref.NAMES if not opts.partial or (HERE/folder/k).is_dir()]
    readers={k:ref.load("readers",k).parse for k in present("readers")}
    def compare(label,source,names,expected=None):
        try:
            want=ref.oracle(source,names)
        except Exception as e:
            raise RuntimeError((label,source,names)) from e
        if expected is not None:
            assert ref.compiled(expected) and expected==want,(label,expected,want)
        for k,reader in readers.items():
            try:
                got=reader(source,names)
                assert ref.compiled(got) and got==want,(got,want)
            except Exception as e:
                raise RuntimeError((k,label,names,source)) from e
        return want
    for i,(names,source) in enumerate(simple()):
        compare(i,source,names)
    print(len(readers),"readers passed 384 generated programs",flush=True)
    if opts.extra:
        for k in present("challenges"):
            cases=list(ref.load("challenges",k).cases())
            assert len(cases)==len(set(r[0] for r in cases))==8
            for label,source,names,a in cases:
                compare((k,label),source,names,a)
        print("challenge programs passed",flush=True)
    folder=opts.folder
    for i,k in enumerate(present(folder)):
        mod=ref.load(folder,k)
        block=compare(k,mod.SOURCE,mod.NAMES)
        spec=ref.load("specialists",k) if (opts.extra and folder=="applications"
                                          and k in present("specialists")) else None
        for seed in (0,1,501712+i):
            state=mod.generate(seed)
            assert state==mod.generate(seed)
            for t in (0,1,2,7,127,10**15):
                x=ref.advance(state,(block,),t)
                assert ref.typed(x) and ref._reference(state,(block,),t)==x
                if t<=127:
                    y=mod.direct(state,t)
                    assert ref.typed(y) and y==x,(k,seed,t)
                if spec:
                    z=spec.advance(state,t)
                    assert ref.typed(z) and z==x,(k,seed,t)
        print(folder,k,"passed",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--partial",action="store_true")
    p.add_argument("--extra",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    run(p.parse_args())
