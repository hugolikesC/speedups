"""Compare syntax data with explicit tuples and independently derived residues."""

import ast
import builtins
from keyword import iskeyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
TESTS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
         ast.GtE: ">=", ast.Gt: ">"}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def split(node, op):
    assert type(node) is ast.BinOp and type(node.op) is op
    return node.left, node.right


def condition(test):
    assert type(test) is ast.Compare and len(test.ops) == len(test.comparators) == 1
    assert type(test.comparators[0]) is ast.Constant and test.comparators[0].value == 0
    ab, c = split(test.left, ast.Add)
    axx, bx = split(ab, ast.Add)
    ax, x1 = split(axx, ast.Mult)
    a, x2 = split(ax, ast.Mult)
    b, x3 = split(bx, ast.Mult)
    assert all(type(v) is ast.Name and v.id == "x" for v in (x1, x2, x3))
    assert all(type(v) is ast.Name for v in (a, b, c))
    names = (a.id, b.id, c.id)
    assert len(set(names)) == 3 and not set(names).intersection(("x", "n"))
    return TESTS[type(test.ops[0])], names


def derive(node, p, tests):
    if type(node) is ast.Name:
        if node.id == "x":
            return "x"
        assert node.id != "n" and abs(p[node.id]) <= 10**6
        return p[node.id]
    if type(node) is ast.Constant:
        assert type(node.value) is int and 0 <= node.value <= 10**6
        return node.value
    if type(node) is ast.UnaryOp:
        assert type(node.op) is ast.USub and type(node.operand) is ast.Constant
        return -derive(node.operand, p, tests)
    if type(node) is ast.BinOp:
        return (OPS[type(node.op)], derive(node.left, p, tests), derive(node.right, p, tests))
    assert type(node) is ast.IfExp
    op, names = condition(node.test)
    coefficients = tuple(p[name] for name in names)
    assert all(abs(v) <= 10**30 for v in coefficients)
    tests.append(coefficients)
    return ("if", op, *coefficients, derive(node.body, p, tests), derive(node.orelse, p, tests))


def dimensions(tree):
    if type(tree) is int or type(tree) is str:
        return 1, 1, int(tree == "x")
    assert type(tree) is tuple and type(tree[0]) is str
    assert len(tree) == (7 if tree[0] == "if" else 3)
    assert all(type(v) is int for v in tree[2:-2])
    nl, hl, dl = dimensions(tree[-2])
    nr, hr, dr = dimensions(tree[-1])
    return 1+nl+nr, 1+max(hl, hr), dl+dr if tree[0] == "*" else max(dl, dr)


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        selected = yes if REL[op]((a*x+b)*x+c, 0) else no
        return point(selected, x)
    op, left, right = tree
    return ARITH[op](point(left, x), point(right, x))


def residue(label, x):
    if label == "last-root":
        if x == 10**15-2:
            return (x-1)*10**6
        return -10**6 if x == 10**15-1 else 0
    if label in ("full-refund", "empty"):
        return 0
    if label == "overlap":
        if 3 <= x <= 5:
            return x+6
        return -x-6 if 9 <= x <= 11 else 0
    if label == "high-degree":
        return int(x == 0)
    if label == "nested":
        return 13 if x == 5 else 0
    if label == "narrow":
        k = 10**14 + 17
        if x == k:
            return (x-3)*(x+2)
        return -(x-3)*(x+2) if x == k+2 else 0
    assert label == "one-cent"
    return int(2 <= x <= 9)


def verify(label, source, p, expected):
    assert label.isascii() and all("a" <= c <= "z" or c == "-" for c in label)
    assert source.isascii() and len(source) <= 1024 and len(source.splitlines()) == 1
    assert type(p) is dict and len(p) <= 64 and all(type(v) is int for v in p.values())
    assert 0 <= p["n"] <= 10**15
    assert all(k.isidentifier() and k[0].isalpha() and not iskeyword(k)
               and not hasattr(builtins, k) for k in p)
    call = ast.parse(source, mode="eval").body
    assert type(call) is ast.Call and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert type(gen) is ast.GeneratorExp
    clause, = gen.generators
    assert clause.target.id == "x" and not clause.ifs and not clause.is_async
    assert clause.iter.func.id == "range" and not clause.iter.keywords
    stop, = clause.iter.args
    assert stop.id == "n"
    assert {v.id for v in ast.walk(call) if type(v) is ast.Name} == set(p) | {"sum", "range", "x"}
    tests = []
    rebuilt = derive(gen.elt, p, tests)
    assert any(a for a, b, c in tests)
    assert type(expected) is tuple and type(expected[0]) is int
    assert expected == (p["n"], rebuilt), label
    n, tree = expected
    nodes, height, degree = dimensions(tree)
    assert nodes <= 95 and height <= 24 and degree <= 8
    if n == 0:
        samples = (0, 1, 2)  # Hypothetical point values only. The sum is empty.
    elif n <= 32:
        samples = range(n)
    else:
        k = 10**14 + 17
        samples = (0, 1, 2, k-1, k, k+1, k+2, k+3, n//2, n-3, n-2, n-1)
    for x in samples:
        assert point(tree, x) == residue(label, x), (label, x)


if __name__ == "__main__":
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and len({r[0] for r in batch}) == 8
    for row in batch:
        assert type(row) is tuple and len(row) == 4
        verify(*row)
