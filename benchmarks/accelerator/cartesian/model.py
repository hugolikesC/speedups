"""Simple exact references for independent-row formula aggregation."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NAMES = ["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]


def load(kind, code):
    fname = {"applications":"workload","new":"workload","challenges":"stress",
             "python":"candidate","specialists":"specialist"}[kind]
    if code not in NAMES:
        raise ValueError(code)
    spec = spec_from_file_location(f"{kind}_{code}",HERE/kind/code/(fname+".py"))
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def shape(expr, count):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1,1,1
    assert type(expr) is tuple and len(expr)==3
    op,a,b=expr
    assert type(op) is str
    if op=="col":
        assert type(a) is int and 0<=a<count and type(b) is int and 0<=b<4
        return 1,1,1
    assert op in ("+","-","*")
    n,d,t = shape(a,count)
    m,e,u = shape(b,count)
    return 1+n+m, 1+max(d,e), t*u if op=="*" else t+u


def validate(tables, expr):
    assert type(tables) is tuple and 1<=len(tables)<=8
    for t in tables:
        assert type(t) is tuple and len(t)<=65536
        for r in t:
            assert type(r) is tuple and len(r)==4
            assert all(type(v) is int and -1000000<=v<=1000000 for v in r)
    n,depth,terms=shape(expr,len(tables))
    assert n<=127 and depth<=32 and terms<=256,(n,depth,terms)
    return terms


def value(expr, rows):
    if type(expr) is int:
        return expr
    op,a,b=expr
    if op=="col":
        return rows[a][b]
    x=value(a,rows)
    y=value(b,rows)
    if op=="+":
        return x+y
    if op=="-":
        return x-y
    return x*y


def brute(tables, expr):
    if prod(map(len,tables))>100000:
        raise ValueError("too many row selections to enumerate")
    return sum(value(expr,rows) for rows in product(*tables))


def expand(expr):
    """Yield terms without merging coefficients, even for repeated expressions."""
    if type(expr) is int:
        yield expr,()
        return
    op,a,b=expr
    if op=="col":
        yield 1,((a,b),)
    elif op=="*":
        for l,u in expand(a):
            for r,v in expand(b):
                yield l*r,u+v
    else:
        yield from expand(a)
        for w,t in expand(b):
            yield (w if op=="+" else -w),t


def oracle(tables, expr):
    """For each term separately, group its factors by the row they read."""
    if not all(tables):
        return 0
    cache = {}
    result = 0
    for coefficient, fields in expand(expr):
        factor = coefficient
        for j, table in enumerate(tables):
            indexes = tuple(sorted(c for i,c in fields if i==j))
            if not indexes:
                factor *= len(table)
            else:
                key = (j,indexes)
                if key not in cache:
                    cache[key]=sum(prod(row[k] for k in indexes) for row in table)
                factor *= cache[key]
        result += factor
    return result
