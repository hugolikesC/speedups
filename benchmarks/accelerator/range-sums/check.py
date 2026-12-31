"""Exercise the exact polynomial sum and every alternative."""
import argparse
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def generate_cases():
    rng=Random(517133)
    for i in range(312):
        d=1+i%5
        def expr(budget,depth):
            if not depth or rng.randrange(6)==0:
                if budget and rng.randrange(4):
                    return ("var",rng.randrange(d))
                return rng.randrange(-7,8)
            op=rng.choice(("+","-","*","*"))
            u=rng.randint(0,budget) if op=="*" else budget
            v=budget-u if op=="*" else budget
            return op,expr(u,depth-1),expr(v,depth-1)
        e=expr(10-d,4)
        if i%3==0:
            bounds=tuple((rng.randrange(4),)+tuple(rng.choice((0,0,1)) for _ in range(k)) for k in range(d))
        elif i%3==1:
            bounds=tuple((rng.randrange(10**15+1),)+tuple(rng.randrange(9) for _ in range(k)) for k in range(d))
        else:
            bounds=tuple((rng.randint(1,5),)+(0,)*k for k in range(d))
        yield i,bounds,e


def check(folder,partial,extra):
    def names(where):
        return [k for k in ref.NAMES if not partial or (HERE/where/k).is_dir()]
    funcs={k:ref.load("python",k).solve for k in names("python")}
    def compare(case,args,expected):
        for k,fn in funcs.items():
            try:
                out=fn(*args)
                assert type(out) is int and out==expected,(out,expected)
            except Exception as exc:
                raise RuntimeError((k,case,args)) from exc

    brute_count=0
    for tag,bounds,e in generate_cases():
        ref.validate(bounds,e)
        answer=ref.oracle(bounds,e)
        if tag%3!=1:
            try:
                exact=ref.brute(bounds,e)
            except ValueError:
                pass
            else:
                assert exact==answer
                brute_count+=1
        compare(tag,(bounds,e),answer)
    print(len(funcs),"candidates passed 312 cases including",brute_count,"enumerations",flush=True)
    if extra:
        for k in names("challenges"):
            cases=list(ref.load("challenges",k).cases())
            assert len(cases)==8 and len(set(x[0] for x in cases))==8
            for name,bounds,e,expected in cases:
                ref.validate(bounds,e)
                assert ref.oracle(bounds,e)==expected and type(expected) is int
                compare((k,name),(bounds,e),expected)
        print("Extra cases passed",flush=True)
    for k in names(folder):
        app=ref.load(folder,k)
        specialist=ref.load("specialists",k) if folder=="applications" and extra else None
        for n in (0,1,3,9,10**12):
            seed=339733+ref.NAMES.index(k)
            args=app.generate(seed,n)
            assert type(args) is tuple and args==app.generate(seed,n)
            ref.validate(*args)
            bounds,expr=args
            assert bounds[0][0]==n and len(bounds) in (2,3)
            assert any(sum(row[1:]) for row in bounds)
            assert all((not any(row[1:]) and row[0]==n) or
                       (sum(row[1:])==1 and row[0]<=2) for row in bounds)
            ans=ref.oracle(*args)
            assert ref.interpolate(*args)==ans
            if n<=9:
                assert app.direct(*args)==ans==ref.brute(*args)
            if specialist:
                assert specialist.solve(*args)==ans
            compare((k,n),args,ans)
        print(folder,k,"passed",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partial",action="store_true")
    p.add_argument("--extra",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    args=p.parse_args()
    check(args.folder,args.partial,args.extra)
