"""Inspect syntax as data and verify points against hand-derived formulas."""

import ast
import builtins
from keyword import iskeyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


RELATIONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
             ast.GtE: ">=", ast.Gt: ">"}
OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def split(node, kind):
    assert isinstance(node, ast.BinOp) and type(node.op) is kind
    return node.left, node.right


def condition(node, params):
    assert isinstance(node, ast.Compare)
    assert len(node.ops) == len(node.comparators) == 1
    zero = node.comparators[0]
    assert isinstance(zero, ast.Constant) and zero.value == 0
    terms, c = split(node.left, ast.Add)
    quadratic, linear = split(terms, ast.Add)
    product, x1 = split(quadratic, ast.Mult)
    a, x2 = split(product, ast.Mult)
    b, x3 = split(linear, ast.Mult)
    assert all(isinstance(x, ast.Name) and x.id == "x" for x in (x1, x2, x3))
    assert all(isinstance(k, ast.Name) for k in (a, b, c))
    names = (a.id, b.id, c.id)
    assert len(set(names)) == 3
    values = tuple(params[key] for key in names)
    assert all(abs(v) <= 10**30 for v in values)
    return (RELATIONS[type(node.ops[0])], *values)


def lower(node, params):
    if isinstance(node, ast.Constant):
        assert 0 <= node.value <= 1000000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -lower(node.operand, params)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return "x"
        assert node.id != "n" and abs(params[node.id]) <= 1000000
        return params[node.id]
    if isinstance(node, ast.BinOp):
        return OPS[type(node.op)], lower(node.left, params), lower(node.right, params)
    assert isinstance(node, ast.IfExp)
    return ("if", *condition(node.test, params), lower(node.body, params), lower(node.orelse, params))


def from_source(text, params):
    assert type(text) is str and text.isascii() and len(text) <= 1024
    assert text.splitlines() == [text]
    assert type(params) is dict and len(params) <= 64
    assert all(type(v) is int for v in params.values())
    for name in params:
        assert type(name) is str and name.isidentifier() and name[0].isalpha()
        assert name.isascii() and name != "x" and not iskeyword(name)
        assert not hasattr(builtins, name)
    (line,) = ast.parse(text).body
    assert isinstance(line, ast.Expr)
    call = line.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    (gen,) = call.args
    assert isinstance(gen, ast.GeneratorExp)
    (clause,) = gen.generators
    assert clause.target.id == "x" and not clause.ifs and not clause.is_async
    stop = clause.iter
    assert isinstance(stop, ast.Call) and stop.func.id == "range" and not stop.keywords
    (bound,) = stop.args
    assert bound.id == "n" and 0 <= params["n"] <= 10**15
    names = [item.id for item in ast.walk(call) if isinstance(item, ast.Name)]
    assert names.count("n") == 1
    assert set(names) - {"sum", "range", "x"} == set(params)
    for item in ast.walk(call):
        if isinstance(item, ast.Constant):
            assert type(item.value) is int
            assert ast.get_source_segment(text, item) == str(item.value)
    return params["n"], lower(gen.elt, params)


def dimensions(tree, comparisons):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 0, 1, 1
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple
    if tree[0] == "if":
        assert len(tree) == 7 and tree[1] in TEST
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
        comparisons.append(tree[1:5])
    else:
        assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    d1, size1, depth1 = dimensions(tree[-2], comparisons)
    d2, size2, depth2 = dimensions(tree[-1], comparisons)
    degree = d1 + d2 if tree[0] == "*" else max(d1, d2)
    return degree, size1 + size2 + 1, max(depth1, depth2) + 1


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return point(yes if TEST[op]((a*x + b)*x + c, 0) else no, x)
    u, v = point(tree[1], x), point(tree[2], x)
    if tree[0] == "-":
        return u - v
    if tree[0] == "+":
        return u + v
    return u * v


def hand_value(label, x):
    if label == "empty":
        return x + 1000000 if x < 2 else -999999
    if label == "ledger":
        return x + (1000003 if x in (3, 4) else 3000007)
    if label == "tangent":
        return 13 - x*x if x == 10**15 - 1 else -13
    if label == "adjacent":
        factor = 5*x if x in (10**15 - 3, 10**15 - 2) else 2
        return 4 + factor * (x + 1)
    if label == "tiers":
        if x <= 3 or x >= 11:
            return -x - 2
        return x + 7 if x <= 7 else 48
    if label == "rebates":
        if x == 4:
            return 8
        return -4 if x in (3, 5) else -21
    if label == "powers":
        return 19 if x < 2 else (16 - x**4) * x * (x + 2) * (x*x + 1)
    assert label == "waiver"
    return -1 if x in (2, 3) else 6*x - 21


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    relations = set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label not in labels
        assert all(word.isalpha() and word.islower() for word in label.split("-"))
        labels.add(label)
        assert type(expected) is tuple and len(expected) == 2
        assert from_source(source, params) == expected, label
        n, tree = expected
        assert type(n) is int
        guards = []
        degree, size, depth = dimensions(tree, guards)
        assert degree <= 8 and size <= 95 and depth <= 24
        assert any(a for op, a, b, c in guards)
        relations.update(op for op, a, b, c in guards)
        if label == "tangent":
            _, a, b, c = guards[0]
            root = n - 1
            assert a*root**2 + b*root + c == 0
            assert a*(root - 1)**2 + b*(root - 1) + c == -1
        if label == "adjacent":
            _, a, b, c = guards[0]
            assert [a*x*x + b*x + c for x in range(n-4, n)] == [2, 0, 0, 2]
        if not n:
            # Structural probes only. The actual comprehension has no terms.
            samples = (0, 1, 2)
        elif n <= 32:
            samples = range(n)
        else:
            samples = (0, 1, 2, 3, 7, n//2, n-5, n-4, n-3, n-2, n-1)
        for x in samples:
            assert point(tree, x) == hand_value(label, x), (label, x)
    assert relations == set(TEST)


if __name__ == "__main__":
    check()
