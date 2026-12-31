"""Check the grammar, the unsimplified trees and hand-derived point values."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
SIGNS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
         ast.GtE: ">=", ast.Gt: ">"}
COMPARE = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
COMBINE = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def binary(node, operation):
    assert isinstance(node, ast.BinOp) and type(node.op) is operation
    return node.left, node.right


def predicate(test, p):
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    zero, = test.comparators
    assert isinstance(zero, ast.Constant) and type(zero.value) is int and zero.value == 0
    leading, c = binary(test.left, ast.Add)
    quadratic, linear = binary(leading, ast.Add)
    ax, x2 = binary(quadratic, ast.Mult)
    a, x1 = binary(ax, ast.Mult)
    b, x3 = binary(linear, ast.Mult)
    assert all(isinstance(v, ast.Name) and v.id == "x" for v in (x1, x2, x3))
    assert all(isinstance(v, ast.Name) and v.id in p and v.id != "n" for v in (a, b, c))
    assert len({a.id, b.id, c.id}) == 3
    coeffs = (p[a.id], p[b.id], p[c.id])
    assert all(abs(v) <= 10**30 for v in coeffs)
    return SIGNS[type(test.ops[0])], *coeffs


def convert(node, p):
    if isinstance(node, ast.IfExp):
        return ("if", *predicate(node.test, p), convert(node.body, p), convert(node.orelse, p))
    if isinstance(node, ast.BinOp):
        return (BINARY[type(node.op)], convert(node.left, p), convert(node.right, p))
    if isinstance(node, ast.Name):
        if node.id == "x":
            return "x"
        assert node.id != "n"
        value = p[node.id]
    else:
        negative = isinstance(node, ast.UnaryOp)
        if negative:
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant) and type(node.value) is int
        value = -node.value if negative else node.value
    assert abs(value) <= 10**6
    return value


def inspect_source(source, p):
    assert type(source) is str and len(source.encode("ascii")) <= 1024
    assert len(source.splitlines()) == 1
    assert type(p) is dict and len(p) <= 64 and 0 <= p["n"] <= 10**15
    for name, value in p.items():
        assert type(name) is str and name.isascii() and name[0].isalpha()
        assert name.isidentifier() and not keyword.iskeyword(name) and not hasattr(builtins, name)
        assert type(value) is int
    root = ast.parse(source, mode="eval").body
    assert isinstance(root, ast.Call) and root.func.id == "sum" and not root.keywords
    generator, = root.args
    assert isinstance(generator, ast.GeneratorExp)
    loop, = generator.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
    n, = loop.iter.args
    assert n.id == "n" and not loop.iter.keywords
    names = {node.id for node in ast.walk(generator.elt) if isinstance(node, ast.Name)}
    assert "n" not in names and names - {"x"} == set(p) - {"n"}
    tests = [node for node in ast.walk(generator.elt) if isinstance(node, ast.IfExp)]
    assert any(predicate(test.test, p)[1] != 0 for test in tests)
    assert any(isinstance(inner, ast.IfExp) for outer in tests for inner in ast.walk(outer.body))
    return p["n"], convert(generator.elt, p)


def size(tree):
    if type(tree) is int:
        return 1, 1, 0
    if tree == "x":
        return 1, 1, 1
    assert type(tree) is tuple
    if tree[0] == "if":
        assert len(tree) == 7 and all(type(c) is int for c in tree[2:5])
    else:
        assert len(tree) == 3
    nl, dl, pl = size(tree[-2])
    nr, dr, pr = size(tree[-1])
    return 1 + nl + nr, 1 + max(dl, dr), pl + pr if tree[0] == "*" else max(pl, pr)


def point(tree, x):
    if tree == "x":
        return x
    if type(tree) is int:
        return tree
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        hit = COMPARE[op]((a*x + b)*x + c, 0)
        return point(yes if hit else no, x)
    return COMBINE[tree[0]](point(tree[1], x), point(tree[2], x))


def by_hand(label, x):
    if label == "last-slot":
        distance = abs(x - (10**15 - 3))
        if distance == 0:
            return 10**6 * (x - 1)
        return x + 1 if distance == 1 else -17
    if label == "limits":
        if x < 2:
            return 0
        return -10**6 * x if x < 4 else 10**6
    if label == "power":
        if x == 8:
            return -2 * x**5
        return x**8 if 4 <= x <= 12 else x**4 * (x - 12)
    if label == "reversal":
        if not 4 <= x <= 10:
            return 11
        if x > 7:
            return -5
        return -3 if x == 7 else 10 - x
    if label == "fork":
        if 2 <= x <= 6:
            return 4 if x == 4 else 2
        return 7 if x > 8 else -1
    if label == "rebate":
        return -50 if x in (2, 4) else 25 - 3*x
    if label == "stages":
        return -x - 1 if x < 21 else 2*x - 9
    raise AssertionError(label)


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    labels = set()
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, source, p, expected = entry
        assert label.isascii() and label.islower() and all(w.isalpha() for w in label.split("-"))
        assert label not in labels
        labels.add(label)
        assert type(expected) is tuple and type(expected[0]) is int
        assert inspect_source(source, p) == expected, label
        n, tree = expected
        nodes, depth, degree = size(tree)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        if label == "stages":
            assert depth == 24 and len(p) == 64
        if label == "power":
            assert degree == 8
        if label == "closed":
            assert n == 0
        samples = range(n) if n <= 32 else (0, 1, *range(n - 6, n))
        for x in samples:
            assert point(tree, x) == by_hand(label, x), (label, x)
    print("Eight tree and point checks passed.")


if __name__ == "__main__":
    main()
