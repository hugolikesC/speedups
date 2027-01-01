"""An independent expression-tree model for exact polynomial fragments."""
import ast
from hashlib import sha256
import json
import keyword
from pathlib import Path
from random import Random
import re
import runpy
import warnings

HERE=Path(__file__).resolve().parent
NAMES=tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SETS=("applications","transfer")
SEEDS=(2436001,9142043)
LIMIT=10**15
ORDER=((0,0),(1,0),(0,1),(2,0),(1,1),(0,2),(3,0),(2,1),(1,2),(0,3))
TOKEN=re.compile(r"[A-Za-z][a-zA-Z0-9_]*|[0-9]+|\*\*|//|<=|>=|==|!=|[()+*/<>=!-]")


def tokens(s):
    parts=TOKEN.findall(s)
    assert "".join(parts)==s.replace(" ",""),s
    return parts


def require(test):
    if not test:
        raise ValueError("invalid expression")


def validate(p):
    require(all(v==0 or (m in ORDER and abs(v)<=LIMIT) for m,v in p.items()))
    return {m:v for m,v in p.items() if v}


def times(p,q):
    answer={}
    for (a,b),v in p.items():
        for (c,d),w in q.items():
            key=a+c,b+d
            answer[key]=answer.get(key,0)+v*w
    return validate(answer)


def model(parts,params,grid):
    """Return the ten coefficients, followed by the common line if present."""
    text=" ".join(parts)
    def number(node):
        if isinstance(node,ast.Name) and node.id in params:
            return params[node.id]
        require(isinstance(node,ast.Constant) and type(node.value) is int)
        require(0<=node.value<=LIMIT and text[node.col_offset:node.end_col_offset]==str(node.value))
        return node.value

    def visit(node):
        if isinstance(node,ast.Name):
            if node.id=="x":
                return {(1,0):1},None
            if node.id=="y" and grid:
                return {(0,1):1},None
        if isinstance(node,(ast.Constant,ast.Name)):
            return validate({(0,0):number(node)}),None
        if isinstance(node,ast.UnaryOp):
            require(isinstance(node.op,(ast.UAdd,ast.USub)))
            p,line=visit(node.operand)
            return ({k:-v for k,v in p.items()} if isinstance(node.op,ast.USub) else p),line
        require(isinstance(node,ast.BinOp))
        p,line=visit(node.left)
        if isinstance(node.op,ast.FloorDiv):
            require(not grid and line is None and p.keys()<={(0,0),(1,0)})
            d=number(node.right)
            require(d>0)
            return {(0,1):1},(p.get((1,0),0),p.get((0,0),0),d)
        if isinstance(node.op,ast.Pow):
            require(isinstance(node.right,ast.Constant))
            n=number(node.right)
            require(n in (2,3))
            square=times(p,p)
            return (square if n==2 else times(square,p)),line
        q,other=visit(node.right)
        require(line is None or other is None or other==line)
        if isinstance(node.op,ast.Mult):
            return times(p,q),line or other
        require(isinstance(node.op,(ast.Add,ast.Sub)))
        sign=1 if isinstance(node.op,ast.Add) else -1
        for k,v in q.items():
            p[k]=p.get(k,0)+sign*v
        return validate(p),line or other

    try:
        require(0<len(parts)<=320)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",SyntaxWarning)
            p,line=visit(ast.parse(text,mode="eval").body)
        return [p.get(m,0) for m in ORDER]+list(line or (0,0,0))
    except (ValueError,SyntaxError):
        return None


def generated():
    for group,seed in zip(SETS,SEEDS):
        for i,name in enumerate(NAMES):
            app=runpy.run_path(str(HERE.parent/group/name/"workload.py"))
            for j in range(3):
                k=seed+i+100*j
                _,params=app["generate"](k,640,480)
                n=640 if "h" in params else 200000
                text,params=app["generate"](k,n,480)
                yield group,name,j,text,params


def fragments(text):
    root=ast.parse(text.strip(),mode="eval").body
    gen=root.args[0]
    charge=gen.elt
    if isinstance(charge,ast.IfExp):
        yield charge.body
        yield charge.orelse
        conditions=[charge.test]
    else:
        yield charge
        conditions=gen.generators[-1].ifs
    for condition in conditions:
        for item in ast.walk(condition):
            if isinstance(item,ast.Compare):
                assert len(item.ops)==1
                yield item.left
                yield item.comparators[0]


def tests():
    for i,name in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"checks"/name/"cases.py"))["cases"]
        for k in (82711+i,602113+i):
            data=list(make(k))
            assert data==list(make(k)) and 60<=len(data)<=120,(name,len(data))
            for src,p,g in data:
                assert type(g) is bool and type(p) is dict and len(p)<=8
                for key,v in p.items():
                    assert re.fullmatch("[A-Za-z][a-zA-Z0-9_]*",key) and not keyword.iskeyword(key)
                    assert key not in ("x","y","range","sum") and type(v) is int and abs(v)<=LIMIT
                yield name,tokens(src),p,g
    rng=Random(1210692)
    for _ in range(900):
        a=rng.choice(("x","(a*x+b)","(x+1)","y","(x//d)","(a-a)","(--x)"))
        b=rng.choice(("b","2","3","(x-y)","x**3","(x//d)","(a*x+b)"))
        src=a+rng.choice((" + "," - "," * "," ** "," // "))+b
        p=dict(a=rng.choice((LIMIT,1,-2,0,5)),b=rng.randint(-97,99),d=rng.randint(-2,12))
        g=bool(rng.randrange(2))
        t=tokens(src)
        yield "combination",t,p,g
        t=t.copy()
        t.insert(rng.randrange(len(t)+1),rng.choice(("(","//",")","!","0","x","*","+","00")))
        yield "insertion",t,p,g
    yield "empty",[],{},False
    for n in (1,2,100,158,159):
        yield "deep",["("]*n+["x"]+[")"]*n,{},False
        yield "signed",["-"]*(2*n+1)+["x"],{},False


def rows():
    for i,(name,t,p,g) in enumerate(tests()):
        assert len(t)<=320,(name,len(t))
        yield dict(Group="check",Label=f"{name}-{i}",Tokens=t,Params=p,Grid=g,Want=model(t,p,g))
    for group,name,j,text,p in generated():
        for i,node in enumerate(fragments(text)):
            t=tokens(ast.get_source_segment(text.strip(),node))
            g="h" in p
            value=model(t,p,g)
            assert value is not None,(group,name,j,t)
            yield dict(Group=group,Label=f"{name}-{j}-{i}",Tokens=t,Params=p,Grid=g,Want=value)


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")


def digest(data):
    return sha256(canonical(data)).hexdigest()


if __name__=="__main__":
    from collections import Counter
    data=list(rows())
    print(Counter((r["Group"],r["Want"] is not None) for r in data),digest(data))
