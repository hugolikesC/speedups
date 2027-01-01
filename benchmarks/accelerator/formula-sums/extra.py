"""Additional, independent shape and boundary checks for a selected reader."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from screen import clean, load, read, same, NAMES


def challenges():
    rng = Random(4477590)
    for i in range(9600):
        n = rng.choice((0,1,13,40,10**15))
        a,b = rng.randint(-90,90),rng.randint(-90,90)
        scale = rng.randint(1,319)
        p = {"n":n,"rate":a,"offset":b,"step":scale}
        line = rng.choice(("((rate*x+offset)//step)","((offset+x*rate)//(step))",
                           "((rate*(x)-(-offset))//step)","((offset+ +rate*x)//step)"))
        x = rng.choice(("x","(x)","(-x)","---x","(+x)","(-(-x))","(x+n-n)","(x*0+x)"))
        other = rng.choice(("0","1","3","5","-7","(-13)","(n-n)","(step-step+2)"))
        op = rng.choice(("<","<=","!=",">=",">","=="))
        if i%4==0:
            s = f"sum({x}**2*{line}+{other}*{line}**2 for x in range(n))"
        elif i%4==1:
            left = f"rate*{x}**2+offset*x"
            s = f"sum(-{x}**3 if {left}{op}step else {other} for x in range(n))"
        elif i%4==2:
            test = f"{line}{op}((rate*x+offset+1)//step)"
            s = f"sum({line}**2+{x}*{other} for x in range(n) if {test})"
        else:
            p["h"] = rng.randrange(111)
            test = f"rate*{x}+offset*y{op}step and (y>=x-7)"
            s = f"sum(-{x}*y**2+{other} for x in range(n) for y in range(h) if {test})"
        if i%13 == 0:
            s = s.replace("sum(","sum((",1).replace(" for x",") for x",1)
        if i%5 == 0:
            s = s.replace("*"," * ").replace(" *  * "," ** ")
        if i%7 == 0:
            s = s.replace("step","divisor_1")
            p["divisor_1"] = p.pop("step")
        if i%17 == 0:
            p["rate"] = rng.choice((-10**15,0,10**15))
        if i%3==0:
            pos = rng.randrange(len(s))
            token = rng.choice((""," ","*","//","**","/","-","+","0","_","(",")","=","n","x","9"))
            s = s[:pos]+token+s[pos+1:]
        yield s,p
    for j in range(1,65):
        for term in (("x+"*j)+"1","-"*j+"x","x"+"*1"*j,"(x"+"-1"*j+")**2",
                     "("*j+"x"+")"*j,"("*j+"x+0"+")"*(j-1)):
            yield f"sum({term} for x in range(n))",{"n":21}
    for k in range(1,57):
        for op in ("==",">",">="):
            test = " and ".join([f"x+y{op}3"]*k)
            s = "sum(x*y for x in range(n) for y in range(h) if "+test+")"
            yield s,{"n":13,"h":8}


def verify(fn):
    if not __debug__:
        raise RuntimeError("enable assertions")
    accepted = valid = total = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",SyntaxWarning)
        for index,(s,p) in enumerate(challenges()):
            source = clean(s,p)
            try:
                expected = read(source,p)
            except (TypeError,ValueError):
                expected = None
            values = p.copy()
            got = fn(source,values)
            assert values == p and tuple(values)==tuple(p)
            assert got is None or same(got,expected),(index,source,p,got,expected)
            valid += expected is not None
            accepted += got is not None
            total += 1
    assert total==10152
    return total,valid,accepted


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("method",choices=NAMES)
    args = ap.parse_args()
    print("Total, valid, read without fallback",verify(load("readers",args.method)["read"]))
