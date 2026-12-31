"""Simple exact references for grouped sums over comparisons and independent rows."""
from bisect import bisect_left,bisect_right
from operator import lt,gt,le,ge,eq,ne
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
import sys

OPS={"*":lambda x,y:True,"==":eq,"!=":ne,"<":lt,">":gt,"<=":le,">=":ge}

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


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1<=len(tables)<=8
    assert type(edges) is tuple and len(edges)==len(tables)-1
    assert type(group) is int and 0<=group<=3
    for c,e in enumerate(edges,1):
        assert type(e) is tuple and len(e)==4
        p,a,op,b=e
        assert type(p) is int and 0<=p<c and type(a) is int and 0<=a<=3
        assert type(b) is int and 0<=b<=3 and type(op) is str and op in OPS
    for t in tables:
        assert type(t) is tuple and len(t)<=16384
        for r in t:
            assert type(r) is tuple and len(r)==4
            assert all(type(v) is int and -1000000<=v<=1000000 for v in r)
    n,depth,terms=shape(expr,len(tables))
    assert n<=95 and depth<=32 and terms<=64,(n,depth,terms)
    return terms


def typed(out):
    assert type(out) is tuple
    last = -1000001
    for row in out:
        assert type(row) is tuple and len(row)==3
        k,n,s=row
        assert type(k) is type(n) is type(s) is int and last<k<=1000000 and n>0
        last=k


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


def brute(tables,edges,group,expr):
    if prod(map(len,tables))>100000:
        raise ValueError("too many combinations for the brute-force control")
    out={}
    for selected in product(*tables):
        if all(OPS[op](selected[p][a],selected[i][b]) for i,(p,a,op,b) in enumerate(edges,1)):
            key=selected[0][group]
            count,total=out.get(key,(0,0))
            out[key]=(count+1,total+value(expr,selected))
    return tuple((k,*out[k]) for k in sorted(out))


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


def incoming(data, op):
    """Turn a child distribution into a function of its parent field."""
    if op=="==":
        return lambda x: data.get(x,0)
    if op=="*":
        total=sum(data.values())
        return lambda x: total
    if op=="!=":
        total=sum(data.values())
        return lambda x: total-data.get(x,0)
    keys=sorted(data)
    sums=[0]
    for key in keys:
        sums.append(sums[-1]+data[key])
    if op=="<":
        return lambda x: sums[-1]-sums[bisect_right(keys,x)]
    if op=="<=":
        return lambda x: sums[-1]-sums[bisect_left(keys,x)]
    if op==">":
        return lambda x: sums[bisect_left(keys,x)]
    if op==">=":
        return lambda x: sums[bisect_right(keys,x)]
    raise ValueError(op)


def reduce_term(tables,edges,group,fields):
    children=[[] for _ in tables]
    for i in reversed(range(len(tables))):
        key=edges[i-1][3] if i else group
        local=[j for t,j in fields if t==i]
        summary={}
        for row in tables[i]:
            v=prod(row[j] for j in local)
            for a,fn in children[i]:
                v*=fn(row[a])
            label=row[key]
            summary[label]=summary.get(label,0)+v
        if i:
            p,a,op,_=edges[i-1]
            children[p].append((a,incoming(summary,op)))
    return summary


def oracle(tables,edges,group,expr):
    """Evaluate a separate tree for the count and for each distributed term."""
    if not all(tables):
        return ()
    counts=reduce_term(tables,edges,group,())
    values=dict.fromkeys(counts,0)
    for coeff,fields in expand(expr):
        for k,v in reduce_term(tables,edges,group,fields).items():
            values[k]+=coeff*v
    return tuple((k,counts[k],values[k]) for k in sorted(counts) if counts[k]>0)
