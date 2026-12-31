"""Deliberately simple per-term calculations for direct and verification mode."""
from bisect import bisect_left, bisect_right
from math import prod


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


def scalar(tables, expr):
    if not all(tables):
        return 0
    total=0
    for scale,fields in expand(expr):
        for t,rows in enumerate(tables):
            local=[j for i,j in fields if i==t]
            if local:
                scale *= sum(prod(row[j] for j in local) for row in rows)
            else:
                scale *= len(rows)
        total+=scale
    return total


def join(tables,edges,group):
    expr=("col",0,0)
    for i in range(1,len(tables)):
        expr=("*",expr,("col",i,0))
    return oracle(tables,tuple((p,a,"==",b) for p,a,b in edges),group,expr)
