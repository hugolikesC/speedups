"""Compare the 24 restricted readers against 192 separately supplied examples."""
import ast
from collections import Counter
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())


def typed(value):
    if type(value) is tuple:
        return tuple(typed(v) for v in value)
    assert type(value) in (str,int)
    return type(value), value


def reference(source,params):
    # Parse only the supplied examples. Never evaluate an input program.
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and "#" not in source
    assert type(params) is dict and all(type(v) is int for v in params.values())
    fn = ast.parse(source.strip(),mode="eval").body
    assert isinstance(fn,ast.Call) and isinstance(fn.func,ast.Name) and fn.func.id == "sum"
    assert len(fn.args) == 1 and not fn.keywords
    gen = fn.args[0]
    assert isinstance(gen,ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    indices = {}
    used = set()
    bounds = []

    def atom(node):
        if isinstance(node,ast.Name):
            used.add(node.id)
            return params[node.id]
        assert isinstance(node,ast.Constant) and type(node.value) is int
        return node.value

    def add(node,row):
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):
            add(node.left,row)
            add(node.right,row)
        elif isinstance(node,ast.BinOp) and isinstance(node.op,ast.Mult):
            factor = atom(node.left)
            assert factor > 0 and node.right.id in indices
            row[1+indices[node.right.id]] += factor
        elif isinstance(node,ast.Name) and node.id in indices:
            row[1+indices[node.id]] += 1
        else:
            row[0] += atom(node)

    for axis in gen.generators:
        r = axis.iter
        assert isinstance(r,ast.Call) and isinstance(r.func,ast.Name) and r.func.id == "range"
        assert len(r.args) == 1 and not r.keywords and not axis.ifs and not axis.is_async
        assert isinstance(axis.target,ast.Name) and axis.target.id not in indices
        assert axis.target.id not in params
        row = [0]*(1+len(indices))
        add(r.args[0],row)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        bounds.append(tuple(row))
        indices[axis.target.id] = len(indices)

    def term(node):
        if isinstance(node,ast.Name) and node.id in indices:
            return ("var",indices[node.id]),1,1,1
        if isinstance(node,ast.BinOp):
            op = {ast.Add:"+",ast.Sub:"-",ast.Mult:"*"}[type(node.op)]
            a,d1,n1,h1 = term(node.left)
            b,d2,n2,h2 = term(node.right)
            degree = d1+d2 if op == "*" else max(d1,d2)
            return (op,a,b),degree,n1+n2+1,max(h1,h2)+1
        if isinstance(node,ast.UnaryOp):
            assert isinstance(node.op,ast.USub) and isinstance(node.operand,ast.Constant)
            c = -atom(node.operand)
        else:
            c = atom(node)
        assert abs(c) <= 10**6
        return c,0,1,1

    expr,degree,nodes,depth = term(gen.elt)
    assert degree+len(indices) <= 10 and nodes <= 63 and depth <= 24
    assert used == set(params)
    return tuple(bounds),expr


def check():
    examples = []
    for key in NAMES:
        rows = runpy.run_path(str(HERE/"edgecases"/key/"stress.py"))["cases"]()
        assert type(rows) is tuple and len(rows)==8
        assert len({row[0] for row in rows})==8
        for name,source,params,expected in rows:
            assert typed(reference(source,params)) == typed(expected),(key,name)
            examples.append((key,name,source,params,typed(expected)))
    errors = Counter()
    for reader in NAMES:
        read = runpy.run_path(str(HERE/"readers"/reader/"reader.py"))["read"]
        for key,name,source,params,want in examples:
            args = params.copy()
            try:
                answer = typed(read(source,args))
                assert want == answer and args == params
            except Exception as e:
                errors[reader] += 1
                if errors[reader] <= 5:
                    print(reader,key,name,type(e).__name__)
    assert not errors,dict(errors)
    print(len(NAMES),"readers,",len(examples),"examples,",len(NAMES)*len(examples),"comparisons")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
