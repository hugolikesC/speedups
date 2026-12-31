"""Verify frame sums by counting exposed strips and overlapping corners."""

import ast
import builtins
import inspect
import keyword
from math import isqrt
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    expression = ast.parse(SOURCE).body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(function.body[-1].value) == ast.dump(expression)
    assert expression.func.id == "sum" and len(expression.args) == 1
    body = expression.args[0]
    assert len(body.generators) == 1
    loop = body.generators[0]
    assert loop.target.id == "x" and loop.iter.func.id == "range"
    assert len(loop.iter.args) == 1 and loop.iter.args[0].id == "n"
    names = {item.id for item in ast.walk(body.elt) if isinstance(item, ast.Name)}
    names.remove("x")
    assert "n" not in names and len(names) < 64
    assert all(name[0].isalpha() and name.isidentifier() and name.isascii()
               and not keyword.iskeyword(name) and not hasattr(builtins, name)
               for name in names)
    coefficients = set()

    def shape(node):
        if isinstance(node, ast.Name):
            return 1, 1, int(node.id == "x")
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 10**6
            return 1, 1, 0
        if isinstance(node, ast.IfExp):
            test = node.test
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], (ast.Gt, ast.LtE))
            assert test.comparators[0].value == 0
            fields = {v.id for v in ast.walk(test.left) if isinstance(v, ast.Name)}
            assert len(fields) == 4 and "x" in fields
            coefficients.update(fields - {"x"})
            left, right, product = node.body, node.orelse, False
        else:
            assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Mult))
            left, right, product = node.left, node.right, isinstance(node.op, ast.Mult)
        a, b, c = shape(left)
        d, e, f = shape(right)
        return 1+a+d, 1+max(b, e), c+f if product else max(c, f)

    size, depth, degree = shape(body.elt)
    assert size <= 95 and depth <= 24 and degree <= 8 and len(coefficients) == 12
    return names | {"n"}, coefficients


def strip_total(p):
    # Complete the square. For a strict test the integer discriminant
    # decreases by one before taking the integer square root.
    def interval(centre2, limit, pixels):
        if limit < 0:
            return 0, 0, pixels
        radius2 = isqrt(limit)
        lo = max(0, (centre2 - radius2 + 1) // 2)
        hi = min(p["n"], (centre2 + radius2) // 2 + 1)
        return lo, max(lo, hi), pixels

    horizontal = (
        interval(p["pb"], p["pb"]**2 + 4*p["pc"] - 1, p["pan"]),
        interval(-p["qb"], p["qb"]**2 - 4*p["qc"], p["pan_extra"]),
    )
    vertical = (
        interval(p["rb"], p["rb"]**2 + 4*p["rc"] - 1, p["lift"]),
        interval(-p["sb"], p["sb"]**2 - 4*p["sc"], p["lift_extra"]),
    )
    columns = sum((b-a)*dx for a, b, dx in horizontal)
    rows = sum((d-c)*dy for c, d, dy in vertical)
    corners = sum(dx*dy*max(0, min(b,d)-max(a,c))
                  for a, b, dx in horizontal for c, d, dy in vertical)
    return p["height"]*columns + p["width"]*rows - corners


def check():
    names, coefficients = syntax()
    count = 0
    for seed in range(-5, 10):
        for n in (*range(13), 17, 26, 48, 79, 120, 301, 10**15):
            p = generate(seed, n)
            assert type(p) is dict and set(p) == names and p["n"] == n
            assert p == generate(seed, n)
            for name, value in p.items():
                assert type(value) is int
                if name != "n":
                    assert abs(value) <= (10**30 if name in coefficients else 10**6)
            assert p["pa"] == p["ra"] == -1 and p["qa"] == p["sa"] == 1
            assert p["width"] > p["pan"] + p["pan_extra"] > 0
            assert p["height"] > p["lift"] + p["lift_extra"] > 0
            expected = strip_total(p)
            assert 0 <= expected <= p["width"] * p["height"] * n
            if n == 10**15:
                assert expected > 0 and p["pc"] < 0 and p["rc"] < 0
                continue
            actual = direct(p)
            assert type(actual) is int and actual == expected, (seed, n)
            count += 1

    # A double root permits the second vertical step for frame five only.
    hand = dict(n=9, width=10, height=8, pan=2, pan_extra=1, lift=1, lift_extra=2,
                pa=-1, pb=6, pc=0, qa=1, qb=-6, qc=8,
                ra=-1, rb=10, rc=-16, sa=1, sb=-10, sc=25)
    assert direct(hand) == strip_total(hand) == sum((0, 16, 24, 31, 31, 40, 10, 10, 0))
    print(count, "small cases passed with syntax, singleton and large-range checks")


if __name__ == "__main__":
    check()
