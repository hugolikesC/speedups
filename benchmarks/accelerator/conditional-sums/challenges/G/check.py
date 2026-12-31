"""Read syntax as data, check unsimplified trees, then compare point values."""

import ast
import builtins
import keyword
import operator
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARE = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
           ast.GtE: ">=", ast.Gt: ">"}


def split(node, operation):
    assert isinstance(node, ast.BinOp) and isinstance(node.op, operation)
    return node.left, node.right


def decode(node, params, coefficients):
    if isinstance(node, ast.Name):
        assert node.id != "n"
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -decode(node.operand, params, coefficients)
    if isinstance(node, ast.BinOp):
        return (BINARY[type(node.op)], decode(node.left, params, coefficients),
                decode(node.right, params, coefficients))

    assert isinstance(node, ast.IfExp)
    test = node.test
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    assert isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value == 0
    ab, c = split(test.left, ast.Add)
    axx, bx = split(ab, ast.Add)
    ax, x1 = split(axx, ast.Mult)
    a, x2 = split(ax, ast.Mult)
    b, x3 = split(bx, ast.Mult)
    assert all(isinstance(v, ast.Name) and v.id == "x" for v in (x1, x2, x3))
    assert all(isinstance(v, ast.Name) and v.id in params and v.id != "n" for v in (a, b, c))
    names = (a.id, b.id, c.id)
    assert len(set(names)) == 3
    coefficients.update(names)
    return ("if", COMPARE[type(test.ops[0])], *(params[key] for key in names),
            decode(node.body, params, coefficients), decode(node.orelse, params, coefficients))


def shape(tree):
    """Return node count, depth, degree and presence of a true quadratic."""
    if type(tree) is int or tree == "x":
        return 1, 1, int(tree == "x"), False
    nl, dl, pl, ql = shape(tree[-2])
    nr, dr, pr, qr = shape(tree[-1])
    degree = pl + pr if tree[0] == "*" else max(pl, pr)
    quadratic = tree[0] == "if" and tree[2] != 0
    return 1 + nl + nr, 1 + max(dl, dr), degree, quadratic or ql or qr


def verify_source(source, params, expected):
    assert source.isascii() and len(source) <= 1024 and len(source.splitlines()) == 1
    assert source.startswith("sum(") and source.endswith(" for x in range(n))")
    module = ast.parse(source)
    assert len(module.body) == 1
    call = module.body[0].value
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 1
    loop = gen.generators[0]
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1 and not loop.iter.keywords
    assert loop.iter.args[0].id == "n"
    fields = {v.id for v in ast.walk(gen.elt) if isinstance(v, ast.Name)} - {"x"}
    assert type(params) is dict and params.keys() == fields | {"n"} and len(params) <= 64
    assert type(params["n"]) is int and 0 <= params["n"] <= 10**15
    coefficients = set()
    tree = decode(gen.elt, params, coefficients)
    assert (params["n"], tree) == expected
    for key in fields:
        assert key.isascii() and key.isidentifier() and key[0].isalpha()
        assert key not in vars(builtins) and not keyword.iskeyword(key) and key != "n"
        bound = 10**30 if key in coefficients else 1000000
        assert type(params[key]) is int and abs(params[key]) <= bound
    count, depth, degree, quadratic = shape(tree)
    assert count <= 95 and depth <= 24 and degree <= 8 and quadratic
    return gen.elt


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
       ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}


def source_point(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return OPS[type(node.op)](source_point(node.left, env), source_point(node.right, env))
    assert isinstance(node, ast.IfExp)
    test = node.test
    passed = OPS[type(test.ops[0])](source_point(test.left, env), 0)
    return source_point(node.body if passed else node.orelse, env)


def tuple_point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, comparison, a, b, c, yes, no = tree
        v = (a * x + b) * x + c
        if v < 0:
            accepted = ("<", "<=", "!=")
        elif v > 0:
            accepted = (">", ">=", "!=")
        else:
            accepted = ("<=", ">=", "==")
        return tuple_point(yes if comparison in accepted else no, x)
    left, right = tuple_point(tree[1], x), tuple_point(tree[2], x)
    if tree[0] == "+":
        return left + right
    if tree[0] == "-":
        return left - right
    assert tree[0] == "*"
    return left * right


def main():
    h = 10**15
    hand = {
        "deadline-root": {h-3: h-3+1000000, h-2: 1000000, h-1: h-1+1000000},
        "edge-switch": {h-3: 1, h-2: 3*h-9, h-1: h-7},
        "tier-chain": {0: 1, 3: 7, 4: 10, 5: 17, 6: -4, 9: 69},
        "degree-eight": {2: 256, 3: 0, 9: 8 * 9**6},
    }
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    for label, source, params, expected in batch:
        assert label.isascii() and all(part.isalpha() and part.islower() for part in label.split("-"))
        assert label not in labels
        labels.add(label)
        node = verify_source(source, params, expected)
        n, tree = expected
        points = range(n) if n <= 64 else (0, 1, n // 2, n-4, n-3, n-2, n-1)
        for x in points:
            value = source_point(node, dict(params, x=x))
            assert tuple_point(tree, x) == value, (label, x)
        if n == 0:
            # The sum has no terms. Probe the retained body separately.
            for x, value in enumerate((-14, -21, -3999992)):
                assert tuple_point(tree, x) == source_point(node, dict(params, x=x)) == value
        for x, value in hand.get(label, {}).items():
            assert 0 <= x < n and tuple_point(tree, x) == value, (label, x)
    assert labels.issuperset(hand)
    print("Eight exact trees and all sampled points verified.")


if __name__ == "__main__":
    main()
