"""Check plain syntax trees and arithmetic at independently chosen positions."""

import ast
import builtins
import keyword
from math import factorial, prod
import operator
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def decode(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024
    assert type(params) is dict and 1 <= len(params) <= 64
    assert all(type(v) is int for v in params.values())
    assert 0 <= params["n"] <= 10**15
    for name in params:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name) and name != "x"

    module = ast.parse(source)
    assert len(module.body) == 1
    call = module.body[0].value
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    comp = call.args[0]
    assert isinstance(comp, ast.GeneratorExp) and len(comp.generators) == 1
    loop = comp.generators[0]
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "n" and not loop.iter.keywords
    used = {"n"}
    leading = []
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    comparisons = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
                   ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}

    def parameter(name, bound):
        assert name != "n" and abs(params[name]) <= bound
        used.add(name)
        return params[name]

    def unsigned(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert source[node.col_offset:node.end_col_offset] == str(node.value)
        assert 0 <= node.value <= 10**6
        return node.value

    def read(node):
        if isinstance(node, ast.Name):
            return "x" if node.id == "x" else parameter(node.id, 10**6)
        if isinstance(node, ast.Constant):
            return unsigned(node)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -unsigned(node.operand)
        if isinstance(node, ast.BinOp):
            return arithmetic[type(node.op)], read(node.left), read(node.right)
        assert isinstance(node, ast.IfExp)
        test = node.test
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert unsigned(test.comparators[0]) == 0
        terms = test.left
        assert isinstance(terms.op, ast.Add) and isinstance(terms.left.op, ast.Add)
        quadratic, linear = terms.left.left, terms.left.right
        for product in (quadratic, quadratic.left, linear):
            assert isinstance(product.op, ast.Mult) and product.right.id == "x"
        names = (quadratic.left.left.id, linear.left.id, terms.right.id)
        assert len(set(names)) == 3
        a, b, c = (parameter(name, 10**30) for name in names)
        leading.append(a)
        return ("if", comparisons[type(test.ops[0])], a, b, c,
                read(node.body), read(node.orelse))

    tree = read(comp.elt)
    assert any(leading) and used == set(params)
    return params["n"], tree


def shape(tree):
    if type(tree) is int or tree == "x":
        return 1, 1, int(tree == "x")
    assert type(tree) is tuple
    if tree[0] == "if":
        assert len(tree) == 7 and all(type(v) is int for v in tree[2:5])
    else:
        assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    n, h, d = shape(tree[-2])
    m, j, e = shape(tree[-1])
    return 1+n+m, 1+max(h, j), d+e if tree[0] == "*" else max(d, e)


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        relation = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
                    "!=": operator.ne, ">": operator.gt, ">=": operator.ge}[op]
        return point(yes if relation((a*x + b)*x + c, 0) else no, x)
    operation = {"+": operator.add, "-": operator.sub, "*": operator.mul}[tree[0]]
    return operation(point(tree[1], x), point(tree[2], x))


def formula(label, x):
    h = 10**15
    if label == "peak":
        return (1000000 if x == h-2 else -1000000) * x**8
    if label == "empty":
        return prod((x+1, x-2, x+3, x-4, x+5, x-6, x+7, x-9 if x in (0, 1) else x+8))
    if label == "bands":
        active = (1 <= x <= 3, x == 3, x in (3, 5), x not in (4, 6),
                  x == 6, 6 <= x <= 8, x == 8, x == 9)
        return prod(j + (j+1)*(x if on else -x) for j, on in enumerate(active, 1))
    if label == "invoice":
        rate = 9 if 4 < x < 10 else (4 if x == 10 else -7)
        return rate * factorial(9) * prod(range(x+1, x+9)) + 85
    if label == "balance":
        # Consecutive integer roots leave no integer strictly between them.
        return 19 * (x*x+3 if x < h-3 else -2) * x*(x+6)
    if label == "capacity":
        factor = 1000000*(x*x-1) if x <= 1 else x+12
        slots = -1000000 if x == 9 else prod(range(x+1, x+5))
        return factor * ((x+1)**2 + 2) * slots
    if label == "conveyors":
        rate = x*x-4 if 1 <= x <= 4 else (x+6 if x in (5, 12) else 8-x*x)
        return rate * (x*x+2*x) * (x**4-7*x*x+3)
    assert label == "waiver"
    if h-5 <= x <= h-3:
        return -3*(x**6+x**3-2)*(x*x-9)
    return 987654**2 - x**8 - 5


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert label.isascii() and label.islower() and label not in labels
        assert all(word.isalpha() for word in label.split("-"))
        labels.add(label)
        assert type(expected) is tuple and type(expected[0]) is int
        assert decode(source, params) == expected, label
        n, tree = expected
        size, height, degree = shape(tree)
        assert size <= 95 and height <= 24 and degree == 8
        if label == "bands":
            assert size == 95
        if label == "invoice":
            assert height == 24
        # The empty job still has an expression. Probe it independently.
        samples = set(range(min(n, 32))) if n else {0, 1, 2, 7}
        if n:
            samples.add(n//2)
            samples.update(range(max(0, n-9), n))
        for x in samples:
            assert point(tree, x) == formula(label, x), (label, x)
    print("Verified eight degree-eight trees, point values and structural bounds.")


if __name__ == "__main__":
    check()
