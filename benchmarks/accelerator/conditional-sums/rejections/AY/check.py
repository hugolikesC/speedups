"""Inspect the fixture syntax and cross-check the two small bills."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def shape(text):
    return ast.dump(ast.parse(text).body[0].value)


def inspect(source, p):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source] and not source.endswith(("\n", "\r"))
    assert type(p) is dict and all(type(v) is int for v in p.values())
    assert 0 <= p["n"] <= 100 and p["a"] != 0
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    call = tree.body[0].value
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and ast.dump(loop.iter) == shape("range(n)")
    assert not loop.ifs and not loop.is_async
    names = {v.id for v in ast.walk(tree) if isinstance(v, ast.Name)}
    assert set(p) == names - {"sum", "x", "range"}
    assert set(p) <= {"n", "a", "b", "c", "rate"}
    assert isinstance(gen.elt, ast.IfExp)
    pred = gen.elt.test
    op, = pred.ops
    assert isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq))
    right, = pred.comparators
    left = pred.left
    errors = []
    if ast.dump(left) == shape("0"):
        errors.append("reversed")
        left, right = right, left
    assert ast.dump(right) == shape("0")
    if ast.dump(left) == shape("a*x*x - b*x + c"):
        errors.append("subtracted")
    else:
        assert ast.dump(left) == shape("a*x*x + b*x + c")
    for key in ("a", "b", "c"):
        if abs(p[key]) > 10**30:
            assert p[key] == -(10**30) - 1
            errors.append("lowcoefficient")
    assert abs(p.get("rate", 0)) <= 10**6
    for node in ast.walk(gen.elt):
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.UAdd):
                errors.append("unaryplus")
            else:
                assert isinstance(node.op, ast.USub)
                if isinstance(node.operand, ast.Name):
                    errors.append("negatedrate")
                elif isinstance(node.operand, ast.UnaryOp):
                    errors.append("doubleminus")
                else:
                    assert isinstance(node.operand, ast.Constant)
        elif isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.FloorDiv):
                errors.append("halfprice")
            else:
                assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        elif isinstance(node, ast.Constant):
            assert type(node.value) is int
            if node.value > 10**6:
                assert node.value == 1000001
                errors.append("lowrebate")
    return errors


def check():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    seen = set()
    for rows, size in ((bad, 3), (good, 4)):
        for row in rows:
            assert type(row) is tuple and len(row) == size
            label, source, params = row[:3]
            assert type(label) is str and label.isascii() and label.isidentifier()
            assert label.islower() and label not in seen
            seen.add(label)
            assert inspect(source, params) == ([label] if size == 3 else [])

    for label, _, p, expected in good:
        assert type(expected) is int
        total = 0
        for x in range(p["n"]):
            charge_band = p["a"] * x * x + p["b"] * x + p["c"]
            if label == "deductrate":
                total += x - p["rate"] if charge_band <= 0 else 4
            else:
                assert label == "signedslope"
                total += 2 * x + 1 if charge_band > 0 else -4
        # The first band includes both roots. The second excludes both.
        by_hand = {"deductrate": 4*4 + (-1 + 0 + 1 + 2),
                   "signedslope": 5*(-4) + (5 + 7 + 9)}
        assert expected == total == by_hand[label]


if __name__ == "__main__":
    check()
