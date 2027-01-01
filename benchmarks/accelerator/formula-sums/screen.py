"""Check that a shortcut produces the precise request or declines the formula."""
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from examples import NAMES, FAMILIES, SEEDS, load, sample, known, read
from common import clean


def inputs():
    for family,seed in zip(FAMILIES,SEEDS):
        for i,k in enumerate(NAMES):
            app = load(family,k)
            for j in range(3):
                key = seed+i+j*100
                _,p = app["generate"](key,640,480)
                w,h = (640,480) if "h" in p else (200000,480)
                source,params = app["generate"](key,w,h)
                yield family,k,j,source,params


def forms(seed):
    rng = Random(seed)
    for family in FAMILIES:
        for label,s,p,_ in sample(family):
            yield "application",s,p
    for label,s,p,_ in known():
        yield "identity",s,p
    for family,k,j,s,p in inputs():
        yield "measurement",s,p
        yield "spaces","  "+s.replace(" ","   ")+" ",p
        yield "extra",s,dict(p,spare=1)
        yield "missing",s,{a:b for a,b in p.items() if a!="n"}
        yield "negative length",s,dict(p,n=-1)
        yield "outer parentheses","("+s+")",p
        yield "empty range",s,dict(p,n=0)
        yield "unfinished",s[:-1],p
        for _ in range(8):
            i = rng.randrange(len(s))
            yield "variation",s[:i]+rng.choice(("+","-","*","/","//","**"," ",""," and ","(",")","<","=","1","n"))+s[i+1:],p
    tests = ("<","<=","==","!=",">",">=")
    for i in range(720):
        a,b,d = rng.randint(-200,200),rng.randint(-40,40),rng.randrange(1,55)
        op = rng.choice(tests)
        x = rng.choice(("x","-x","+(x)","3*x","(x-1)","(x+x)","((x))"))
        charge = rng.choice((x,x+"**2","(-"+x+")**3","("+x+"+4)*x","(-3*("+x+"-6))"))
        base = {"n":rng.choice((0,1,4,8,900,10**15))}
        phase = f"(({a}*x+{b})//{d})"
        other = f"(({a}*x+{b+1})//{d})"
        if i%4 == 0:
            expr = f"sum({charge} if {a}*x**2 + x {op} {b} else -x for x in range(n))"
        elif i%4 == 1:
            expr = f"sum({charge} + {phase}**3 - x*{phase} for x in range(n))"
        elif i%4 == 2:
            expr = f"sum({charge}+{phase} if {phase}{op}{other} else {phase} for x in range(n))"
        else:
            base["h"] = 517
            expr = f"sum(x*y+{charge} for x in range(n) for y in range(h) if {a}*x+y{op}{b} and y>=x-2)"
        yield "algebra",expr,base
    for term in ("00","0002","2**3**2","001","0x10","1_000","9**x","x**(1+1)","x**4",
                 "x**0","x**1","00*x","1/2","x*(x**3)","x*y","x+n-h","True","1//0","x//-2",
                 "x//(+2)","x//(1+2)","x//2//2","(x*x)//2","(x//2)+(x//3)","(x//2)**2",
                 "1 if x == 1 else 2 if x == 2 else 3","x**+2","x < 2","1 if 0<x<5 else 0",
                 "x if x//2 < 3 else 0","-x**2","(-x)**2","(-(-(-x)))","+-x**3","0**2",
                 "0*99999999999999999999", "x"*90,"0"+"+x"*34,"-"*32+"x","+"*30+"x",
                 "("*201+"x"+")"*201,"1000001","-1000000","2*500001","(-4)//2","(1//2)*0"):
        yield "corner",f"sum({term} for x in range(n))",{"n":8}


def same(a,b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return type(a) in (str,int) and a==b


def screen(names=NAMES,seed=909119):
    if not __debug__:
        raise RuntimeError("enable assertions")
    active = {k:load("readers",k)["read"] for k in names}
    errors = {}
    totals = {"valid":0,"invalid":0}
    hits = {k:0 for k in active}
    for j,(group,source,p) in enumerate(forms(seed)):
        source = clean(source,p)
        try:
            target = read(source,p)
        except (ValueError,TypeError):
            target = None
        totals["valid" if target is not None else "invalid"] += 1
        for k,fn in list(active.items()):
            copy = p.copy()
            try:
                got = fn(source,copy)
            except Exception as why:
                errors[k] = [group,j,type(why).__name__]
                del active[k]
                continue
            if copy != p or list(copy) != list(p) or any(type(v) is not int for v in copy.values()):
                errors[k] = [group,j,"changed inputs"]
            elif got is None:
                continue
            elif not same(got,target):
                errors[k] = [group,j,"different request" if target is not None else "accepted invalid input"]
            elif group == "measurement":
                hits[k] += 1
            if k in errors:
                del active[k]
    return totals,errors,{k:hits[k] for k in active}


if __name__ == "__main__":
    print(screen())
