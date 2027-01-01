"""Structural reference for the formula front end. Arithmetic is checked later."""
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from expressions import generated,require,tokens

OPS=("<","<=",">",">=","==","!=")
FORBIDDEN=set("sum range for if else in and or not".split())
NONTERM=set(OPS+("!","=","/"))|FORBIDDEN


def partition(t,delims):
    level=0
    pieces=[]
    start=0
    for i,name in enumerate(t):
        if name=="(":
            level+=1
        elif name==")":
            level-=1
            require(level>=0)
        elif level==0 and name in delims:
            pieces.extend((t[start:i],name))
            start=i+1
    require(level==0)
    pieces.append(t[start:])
    return pieces


def strip(t):
    while t and t[0]=="(" and t[-1]==")":
        depth=0
        for end,word in enumerate(t):
            depth+=(word=="(")-(word==")")
            if depth==0:
                break
        if depth or end!=len(t)-1:
            break
        t=t[1:-1]
    return t


def piece(t):
    require(len(t)>0 and not NONTERM.intersection(t))
    partition(t,())
    return t


def shape(t):
    try:
        t=strip(t)
        require(t[:2]==["sum","("] and t[-1:]==[")"])
        words=partition(t[2:-1],("for",))
        require(len(words) in (3,5))
        grid=len(words)==5
        if grid:
            require(words[2]==tokens("x in range(n)"))
        last=words[-1]
        require(last[:6]==tokens("y in range(h)" if grid else "x in range(n)"))
        condition=None
        if len(last)>6:
            require(last[6]=="if")
            condition=last[7:]
        pay=partition(strip(words[0]),("if","else"))
        require(len(pay)==1 or (len(pay)==5 and not grid and condition is None
                                and pay[1::2]==["if","else"]))
        then=piece(pay[0])
        other=[]
        if len(pay)>1:
            condition=pay[2]
            other=piece(pay[4])
        checks=[]
        if condition is not None:
            parts=partition(strip(condition),("and",))
            require(grid or len(parts)==1)
            for cmp in parts[::2]:
                s=partition(strip(cmp),OPS)
                require(len(s)==3 and (not grid or s[1]!="!="))
                checks.append(dict(L=piece(s[0]),R=piece(s[2]),Op=s[1]))
        return dict(Then=then,Else=other,Grid=grid,Checks=checks)
    except ValueError:
        return None


def variants():
    rng=Random(9111734)
    for group,name,j,source,p in generated():
        t=tokens(source)
        for i in (1,2,5):
            yield ["("]*i+t+[")"]*i
        yield t[:-1]
        yield ["sum","(","("]+t[2:-1]+[")",")"]
        for k in range(28):
            x=t.copy()
            start=rng.randrange(len(x))
            inserted=rng.choice(["and","not","or","sum","for","if","in","else","y","h","n","x",
                                 "range","0","(",")","<=",">=","!=","==","!","/","//","=","**","*","-", "+"])
            if k%4==0:
                del x[start:start+1+k%5]
            elif k%4==1:
                x.insert(start,inserted)
            elif k%4==2:
                x[start]=inserted
            else:
                end=rng.randrange(start+1,len(x)+1)
                x[start:end]=["("]+x[start:end]+[")"]
            yield x
    for width in (0,1,2,6,45):
        def par(s):
            return "("*width+s+")"*width
        for grid in (False,True):
            loop=" for x in range(n)"+(" for y in range(h)" if grid else "")
            for term in ("x","()","(x*2)","a+","0 // foo","and","in","other","a1","not"):
                pay=par(term)
                yield tokens(par("sum("+pay+loop+")"))
                for op in (*OPS,"!","/","="):
                    cond=par("(x+1) "+op+" (7)")
                    if width<6 and grid:
                        cond=par(cond+" and (y < z)")
                    yield tokens("sum("+pay+loop+" if "+cond+")")
                    yield tokens("sum("+par("(x) if "+cond+" else (3)")+loop+")")
    yield []
    yield ["("]*160+[")"]*160


def rows():
    for i,t in enumerate(variants()):
        if len(t)<=320:
            yield dict(Group="check",Label=f"variation-{i}",Tokens=t,Want=shape(t))
    for group,name,j,text,_ in generated():
        t=tokens(text)
        expected=shape(t)
        assert expected is not None,(name,text)
        yield dict(Group=group,Label=f"{name}-{j}",Tokens=t,Want=expected)


if __name__=="__main__":
    from collections import Counter
    print(Counter((r["Group"],r["Want"] is not None) for r in rows()))
