"""Cross-check duration histograms and boundary loads."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def synthetic():
    rng=Random(319270)
    for i in range(576):
        n=rng.choice([0,1,7,8,27,43,128,10**15-i])
        events=[]
        for j in range(rng.randrange(0,100)):
            a,b=sorted((rng.randint(0,n),rng.randint(0,n)))
            w=rng.choice([-1000000,0,1000000,rng.randint(-47,48)])
            events.append((a,b,w))
            if j%11==0:
                events.append((a,b,-w if i%2 else w))
        rng.shuffle(events)
        yield n,tuple(events)


def check(folder,extra):
    candidates={k:ref.load("python",k).solve for k in ref.NAMES}
    def compare(label,n,e,want=None):
        ref.validate(n,e)
        expected=ref.oracle(n,e)
        ref.exact(expected,n,e)
        assert expected==ref.second(n,e)
        if want is not None:
            assert type(want) is tuple and expected==want,(label,expected,want)
        if n<=128:
            assert expected==ref.dense(n,e),label
        for k,solver in candidates.items():
            ans=solver(n,e)
            ref.exact(ans,n,e)
            assert ans==expected,(k,label,n,ans[:4],expected[:4])
        return expected
    for i,(n,e) in enumerate(synthetic()):
        compare(i,n,e)
    print("576 generated problems passed",flush=True)
    if extra:
        for key in ref.NAMES:
            data=list(ref.load("challenges",key).cases())
            assert len(data)==len({row[0] for row in data})==8
            for label,n,e,answer in data:
                compare((key,label),n,e,answer)
        print("192 edge cases passed",flush=True)
    for j,k in enumerate(ref.NAMES):
        app=ref.load(folder,k)
        expert=ref.load("specialists",k) if extra and folder=="applications" else None
        for seed in (0,1,125763+j):
            for count,n in ((0,0),(1,1),(2,5),(16,37),(35,128),(40,735),(192,100000),(384,10**15)):
                args=app.generate(seed,count,n)
                assert type(args) is tuple and args[0]==n and args==app.generate(seed,count,n),(k,n)
                ans=compare((k,seed),*args)
                if n<=735:
                    x=app.direct(*args)
                    assert type(x) is tuple and x==ans,(k,n)
                if expert:
                    x=expert.solve(*args)
                    assert type(x) is tuple and x==ans,(k,n,x,ans)
        print(folder,k,"passed",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    opts=p.parse_args()
    check(opts.folder,opts.extra)
