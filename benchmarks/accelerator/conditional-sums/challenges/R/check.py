"""Read syntax as data and check each tree against hand-derived slot rules."""

import ast
import builtins
import keyword
import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Lt: "<", ast.LtE: "<=",
       ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
CALC = {"+": operator.add, "-": operator.sub, "*": operator.mul,
        "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
        "==": operator.eq, "!=": operator.ne}


def read(source, params, points):
    assert source.isascii() and len(source) <= 1024 and source.splitlines() == [source]
    assert type(params) is dict and len(params) <= 64 and 0 <= params["n"] <= 10**15
    for key, value in params.items():
        assert type(value) is int and key.isascii() and key.isidentifier() and key[0].isalpha()
        assert key != "x" and key not in vars(builtins) and not keyword.iskeyword(key)
    statement, = ast.parse(source).body
    call = statement.value
    assert isinstance(statement, ast.Expr) and isinstance(call, ast.Call)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert stop.id == "n"
    used = {"n"}
    tests = []

    def predicate(test):
        assert isinstance(test, ast.Compare)
        op, = test.ops
        zero, = test.comparators
        assert isinstance(zero, ast.Constant) and ast.get_source_segment(source, zero) == "0"
        lhs = test.left
        assert isinstance(lhs.op, ast.Add) and isinstance(lhs.left.op, ast.Add)
        axx, bx = lhs.left.left, lhs.left.right
        for node in (axx, axx.left, bx):
            assert isinstance(node.op, ast.Mult) and node.right.id == "x"
        names = axx.left.left.id, bx.left.id, lhs.right.id
        assert len(set(names)) == 3 and not {"x", "n"}.intersection(names)
        used.update(names)
        a, b, c = (params[key] for key in names)
        assert a and max(abs(a), abs(b), abs(c)) <= 10**30
        assert b*b - 4*a*c == a*a  # root separation squared is one
        center = (-b) // (2*a)
        points.update(range(center - 2, center + 4))
        tests.append(OPS[type(op)])
        return "if", OPS[type(op)], a, b, c

    def convert(node):
        if isinstance(node, ast.IfExp):
            return (*predicate(node.test), convert(node.body), convert(node.orelse))
        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)], convert(node.left), convert(node.right)
        if isinstance(node, ast.Name):
            if node.id == "x":
                return "x"
            assert node.id != "n"
            used.add(node.id)
            value = params[node.id]
        else:
            neg = isinstance(node, ast.UnaryOp)
            if neg:
                assert isinstance(node.op, ast.USub)
                node = node.operand
            assert isinstance(node, ast.Constant) and type(node.value) is int
            assert str(node.value) == ast.get_source_segment(source, node)
            value = -node.value if neg else node.value
        assert abs(value) <= 10**6
        return value

    tree = convert(gen.elt)
    assert used == params.keys() and tests
    return (params["n"], tree), tests


def metrics(tree):
    if type(tree) is not tuple:
        assert type(tree) is int or tree == "x"
        return 1, 1, int(tree == "x")
    assert len(tree) == (7 if tree[0] == "if" else 3)
    sa, da, pa = metrics(tree[-2])
    sb, db, pb = metrics(tree[-1])
    return 1 + sa + sb, 1 + max(da, db), pa + pb if tree[0] == "*" else max(pa, pb)


def value(tree, x):
    if type(tree) is not tuple:
        return x if tree == "x" else tree
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return value(yes if CALC[op]((a*x+b)*x+c, 0) else no, x)
    op, left, right = tree
    return CALC[op](value(left, x), value(right, x))


def rule(label, x):
    # Use root membership and simplified charges, never quadratic evaluation.
    h, m = 10**15, 10**6
    if label == "empty":
        return m - x if x in (-1, 0) else -m
    if label == "both-ends":
        return -3*x - m if x in (0, 1) else 7
    if label == "right-edge":
        return x*(x+m) - 7 if x in (h-1, h) else 2 - x
    if label == "last-pair":
        return (x+21) * (x*x + m if x in (h-2, h-1) else -2)
    if label == "open-gap":
        return 9
    if label == "overlap":
        return (x+8 if x in (5, 6) else x-3) * (13 if x in (4, 5) else -1)
    if label == "nested":
        if x == 2:
            return m + x
        if x == 3:
            return -m * x
        return x + 4
    assert label == "half-slots"
    return x*(x-2) if x == h//2 else -1 - x - m


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels, comparisons = set(), set()
    for label, source, params, expected in records:
        assert label.isascii() and label.islower() and all(s.isalpha() for s in label.split("-"))
        assert label not in labels
        labels.add(label)
        n, tree = expected
        points = {0, n // 2, n - 1, n}
        parsed, tests = read(source, params, points)
        assert parsed == expected, label
        comparisons.update(tests)
        size, depth, degree = metrics(tree)
        assert size <= 95 and depth <= 24 and degree <= 8
        if n <= 32:
            points.update(range(n))
        for x in points:
            # Formula checks include out-of-domain neighbors. They never
            # contribute to the comprehension over [0, n).
            assert value(tree, x) == rule(label, x), (label, x)
    assert comparisons == {"<", "<=", ">", ">=", "==", "!="}


if __name__ == "__main__":
    check()
    print("All eight adjacent-root cases passed.")
