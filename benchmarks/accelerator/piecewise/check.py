"""Cross-check exact piecewise totals and boundaries."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def synthetic():
    rng=Random(319270)
    for i in range(480):
        n=rng.randrange(0,97)
        r,s=rng.randrange(-12,115),rng.randrange(-9,105)
        a=rng.randrange(-6,7)
        inner=("if",ref.OPS[i%6],a,-a*(r+s),a*r*s,("*","x","x"),("-",-23,"x"))
        price=("if",ref.OPS[(i//6)%6],0,rng.randrange(-5,6),-s,inner,rng.randint(-20,20))
        qty=("if",rng.choice(ref.OPS),rng.randint(-3,3),-3*r,r*s,"x",inner)
        expr=("*",price,qty)
        if i%9==0:
            expr=("*",expr,expr)
        yield n,expr
    for i in range(96):
        n=10**15-i
        k=n-1-i%13
        left=("if",ref.OPS[i%6],1,-(2*k+1),k*(k+1),"x",999999)
        right=("if",ref.OPS[(i//6)%6],-1,2*k,-k*k,-1,"x")
        yield n,("*",("+",left,right),("-",left,right))


def check(folder,extra):
    candidates={k:ref.load("python",k).solve for k in ref.NAMES}
    def compare(label,n,e,want=None):
        ref.validate(n,e)
        expected=ref.oracle(n,e)
        if want is not None:
            assert type(want) is int and expected==want,(label,expected,want)
        if n<=128:
            assert expected==sum(ref.value(e,x) for x in range(n)),label
        for k,solver in candidates.items():
            ans=solver(n,e)
            assert type(ans) is int and ans==expected,(k,label,n,ans,expected)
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
            for n in (0,1,5,37,128,735,100000,10**15):
                args=app.generate(seed,n)
                assert type(args) is tuple and args[0]==n and args==app.generate(seed,n),(k,n)
                ans=compare((k,seed),*args)
                if n<=735:
                    x=app.direct(*args)
                    assert type(x) is int and x==ans,(k,n)
                if expert:
                    x=expert.solve(*args)
                    assert type(x) is int and x==ans,(k,n,x,ans)
        print(folder,k,"passed",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    opts=p.parse_args()
    check(opts.folder,opts.extra)
