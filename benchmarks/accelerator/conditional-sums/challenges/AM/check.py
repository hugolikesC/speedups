"""Read syntax as data and check the provided tuples against independent values."""

import ast
import builtins
import keyword
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def representation(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 1024
    assert type(params) is dict and len(params) <= 64 and 0 <= params["n"] <= 10**15
    for key, value in params.items():
        assert key.isascii() and key.isidentifier() and key[0].isalpha()
        assert not keyword.iskeyword(key) and key != "x" and key not in vars(builtins)
        assert type(value) is int
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr) and statement.value.func.id == "sum"
    assert not statement.value.keywords
    gen, = statement.value.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert not loop.ifs and not loop.is_async and loop.target.id == "x"
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert stop.id == "n"
    uses = Counter()
    quadratic = False

    def read_param(node, bound):
        assert isinstance(node, ast.Name) and node.id not in ("n", "x")
        uses[node.id] += 1
        value = params[node.id]
        assert abs(value) <= bound
        return value

    def split(node, kind):
        assert isinstance(node, ast.BinOp) and isinstance(node.op, kind)
        return node.left, node.right

    def condition(node):
        nonlocal quadratic
        assert isinstance(node, ast.Compare)
        op, = node.ops
        zero, = node.comparators
        assert isinstance(zero, ast.Constant) and type(zero.value) is int and zero.value == 0
        subtotal, c = split(node.left, ast.Add)
        square, linear = split(subtotal, ast.Add)
        ax, x1 = split(square, ast.Mult)
        a, x2 = split(ax, ast.Mult)
        b, x3 = split(linear, ast.Mult)
        assert x1.id == x2.id == x3.id == "x" and len({a.id, b.id, c.id}) == 3
        values = tuple(read_param(k, 10**30) for k in (a, b, c))
        quadratic |= values[0] != 0
        symbols = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
                   ast.Eq: "==", ast.NotEq: "!="}
        return (symbols[type(op)], *values)

    def convert(node):
        # Return the representation, degree, number of nodes and depth.
        if isinstance(node, ast.Name):
            if node.id == "x":
                return "x", 1, 1, 1
            return read_param(node, 10**6), 0, 1, 1
        if isinstance(node, (ast.Constant, ast.UnaryOp)):
            sign = 1
            if isinstance(node, ast.UnaryOp):
                assert isinstance(node.op, ast.USub)
                sign, node = -1, node.operand
            assert isinstance(node, ast.Constant) and type(node.value) is int
            assert 0 <= node.value <= 10**6
            return sign * node.value, 0, 1, 1
        if isinstance(node, ast.IfExp):
            prefix = ("if", *condition(node.test))
            left, right = node.body, node.orelse
        else:
            prefix = ({ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)],)
            left, right = node.left, node.right
        a, da, na, ha = convert(left)
        b, db, nb, hb = convert(right)
        degree = da + db if prefix[0] == "*" else max(da, db)
        return (*prefix, a, b), degree, 1 + na + nb, 1 + max(ha, hb)

    tree, degree, size, depth = convert(gen.elt)
    assert quadratic and degree <= 8 and size <= 95 and depth <= 24
    assert set(uses) == params.keys() - {"n"} and max(uses.values()) > 1
    return params["n"], tree


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        q = (a*x + b)*x + c
        truth = {"<": q < 0, "<=": q <= 0, ">": q > 0, ">=": q >= 0,
                 "==": q == 0, "!=": q != 0}
        return point(yes if truth[op] else no, x)
    op, lhs, rhs = node
    left, right = point(lhs, x), point(rhs, x)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def independent(label, x):
    # Hand-factored signs, exceptional prices and polynomial identities.
    if label == "empty":
        return -10**6 if x == 0 else 10**12 + 10**6
    if label == "last-slot":
        return 17*x + 24 if x == 10**15-1 else -x
    if label == "swapped":
        left = 2*x-7 if 1 <= x <= 3 else 3*x-2
        return left * (2*x-3 if x in (1, 2) else 10)
    if label == "alternatives":
        return {3: -33, 7: -29}.get(x, -11)
    if label == "limits":
        return -10**12 if x < 2 else 10**6 * (x-1)
    if label == "powers":
        return (x*x-9)**4 if 2 <= x <= 4 else 3*(x+2)*(x-3)**4
    if label == "siblings":
        return 999988 + (-45 if x in (4, 8) else 45)
    assert label == "cascade"
    if x < 3 or x > 17:
        return 3*(x+3)
    if x in (8, 12):
        return -9
    return 9*(x+1) if 9 <= x <= 11 else -27


def main():
    items = cases()
    assert type(items) is tuple and len(items) == 8
    seen = set()
    checks = 0
    for label, source, params, expected in items:
        assert label.isascii() and label.islower() and all(s.isalpha() for s in label.split("-"))
        assert label not in seen
        seen.add(label)
        assert type(expected) is tuple and representation(source, params) == expected
        assert representation(source, dict(reversed(tuple(params.items())))) == expected
        n, tree = expected
        # Probe the empty body algebraically without claiming a summand.
        probes = (0, 1) if n == 0 else range(min(n, 64))
        if n > 64:
            probes = (*probes, n//2, n-3, n-2, n-1)
        for x in probes:
            assert point(tree, x) == independent(label, x), (label, x)
            checks += 1
    print("Eight exact trees in both parameter orders and", checks, "point checks verified")


if __name__ == "__main__":
    main()
