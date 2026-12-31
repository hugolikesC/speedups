"""Check syntax as data, tree shape, and exact prices at selected positions."""

import ast
import builtins
import keyword
import operator
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def parse_data(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 1024
    assert source.startswith("sum(") and source.endswith(" for x in range(n))")
    call = ast.parse(source).body[0].value
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    loop, = gen.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and loop.iter.args[0].id == "n"
    used = {"n"}
    leading = []
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    relations = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
                 ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}

    def literal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert ast.get_source_segment(source, node) == str(node.value)
        assert 0 <= node.value <= 10**6
        return node.value

    def read(node):
        if isinstance(node, ast.Name):
            if node.id == "x":
                return "x"
            assert node.id != "n" and abs(params[node.id]) <= 10**6
            used.add(node.id)
            return params[node.id]
        if isinstance(node, ast.Constant):
            return literal(node)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -literal(node.operand)
        if isinstance(node, ast.BinOp):
            return arithmetic[type(node.op)], read(node.left), read(node.right)
        assert isinstance(node, ast.IfExp)
        test = node.test
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert literal(test.comparators[0]) == 0
        poly = test.left
        assert isinstance(poly.op, ast.Add) and isinstance(poly.left.op, ast.Add)
        quadratic, linear = poly.left.left, poly.left.right
        assert all(isinstance(part.op, ast.Mult) for part in (quadratic, quadratic.left, linear))
        assert quadratic.right.id == quadratic.left.right.id == linear.right.id == "x"
        names = quadratic.left.left.id, linear.left.id, poly.right.id
        assert len(set(names)) == 3 and "n" not in names and "x" not in names
        used.update(names)
        a, b, c = (params[name] for name in names)
        leading.append(a)
        return "if", relations[type(test.ops[0])], a, b, c, read(node.body), read(node.orelse)

    tree = read(gen.elt)
    assert used == params.keys() and any(leading)
    return params["n"], tree


def shape(node):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        assert len(node) == 7
        assert all(type(z) is int and abs(z) <= 10**30 for z in node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    ld, lh, lc = shape(node[-2])
    rd, rh, rc = shape(node[-1])
    return (ld + rd if node[0] == "*" else max(ld, rd)), max(lh, rh)+1, lc+rc+1


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        relation = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
                    "!=": operator.ne, ">=": operator.ge, ">": operator.gt}[op]
        return point(yes if relation((a*x + b)*x + c, 0) else no, x)
    fn = {"+": operator.add, "-": operator.sub, "*": operator.mul}[tree[0]]
    return fn(point(tree[1], x), point(tree[2], x))


def reference(label, x):
    if label == "void-batch":
        return 1000000 if x > 1 else -1000000
    if label == "last-sale":
        return -(x+17) if x == 10**15-1 else x+17
    if label == "narrow-credit":
        return 1000000 * (1-x if x == 10**15-2 else 1+x)
    if label == "double-reversal":
        sign = -1 if (2 <= x <= 9) != (6 <= x <= 12) else 1
        return sign * (890 - 17*x)
    if label == "price-exceptions":
        return {3: -44, 8: 0}.get(x, 41)
    if label == "fractional-cutoff":
        return 7*x-295 if 3 <= x <= 5 else 305-7*x
    if label == "eighth-power":
        return (x**8 - 169) * (1 if x < 2 else -1)
    assert label == "inactive-offset"
    return x-125 + (1000000 if x >= 2 else -1000000)


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    probes = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert re.fullmatch("[a-z]+(-[a-z]+)*", label) and label not in labels
        labels.add(label)
        assert type(params) is dict and len(params) <= 64
        for key, value in params.items():
            assert re.fullmatch("[A-Za-z][A-Za-z0-9_]*", key)
            assert not keyword.iskeyword(key) and not hasattr(builtins, key) and key != "x"
            assert type(value) is int and abs(value) <= 10**30
        assert type(expected) is tuple and expected == parse_data(source, params), label
        n, tree = expected
        assert type(n) is int and 0 <= n <= 10**15
        degree, depth, size = shape(tree)
        assert degree <= 8 and depth <= 24 and size <= 95
        if n == 0:
            # Probe the formal expression even though the batch visits no positions.
            positions = (0, 1, 2)
        elif n <= 100:
            positions = range(n)
        else:
            positions = (0, 1, 2, 3, n//2, n-5, n-4, n-3, n-2, n-1)
        for x in positions:
            assert point(tree, x) == reference(label, x), (label, x)
            probes += 1
    print("All eight representations and", probes, "algebraic probes passed.")


if __name__ == "__main__":
    main()
