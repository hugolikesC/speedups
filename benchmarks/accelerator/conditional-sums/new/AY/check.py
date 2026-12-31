"""Check the published syntax and count tariff classes independently."""

import ast
import builtins
import inspect
import keyword
from math import isqrt
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate


def schema():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    source = ast.parse(SOURCE).body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(function.body[-1].value) == ast.dump(source)
    names = {node.id for node in ast.walk(source) if isinstance(node, ast.Name)}
    names -= {"x", "range", "sum"}
    assert "n" in names and len(names) <= 64
    for name in names:
        assert name[0].isalpha() and not keyword.iskeyword(name)
        assert not hasattr(builtins, name)
    coefficients = set()
    guards = [node.test for node in ast.walk(source) if isinstance(node, ast.IfExp)]
    assert len(guards) == 4
    for guard in guards:
        assert isinstance(guard, ast.Compare) and len(guard.ops) == 1
        assert guard.comparators[0].value == 0
        fields = {node.id for node in ast.walk(guard.left) if isinstance(node, ast.Name)}
        assert "x" in fields and len(fields) == 4
        coefficients.update(fields - {"x"})

    def shape(expr):
        if isinstance(expr, ast.Name):
            return 1, 1, int(expr.id == "x")
        if isinstance(expr, ast.Constant):
            assert type(expr.value) is int and 0 <= expr.value <= 10**6
            return 1, 1, 0
        if isinstance(expr, ast.IfExp):
            left, right, product = expr.body, expr.orelse, False
        else:
            assert isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Mult))
            left, right, product = expr.left, expr.right, isinstance(expr.op, ast.Mult)
        n1, h1, d1 = shape(left)
        n2, h2, d2 = shape(right)
        return 1+n1+n2, 1+max(h1, h2), d1+d2 if product else max(d1, d2)

    count, depth, degree = shape(source.args[0].elt)
    assert count <= 95 and depth <= 24 and degree <= 8
    return names, coefficients


def invoice(p):
    # Recover the inclusive delivery band from its endpoint sum and product.
    n = p["n"]
    access = -p["gap_b"] // 2
    assert p["gap_a"] == 1 and p["gap_b"] == -2*access and p["gap_c"] == access**2
    assert p["band_a"] == -1
    pair_sum = p["band_b"]
    width = isqrt(pair_sum**2 + 4*p["band_c"])
    first, last = (pair_sum - width)//2, (pair_sum + width)//2
    assert first + last == pair_sum and first * last == -p["band_c"]
    assert p["yard_a"] == 1 and p["yard_b"] == -2*access
    # Strict distance excludes positions exactly at the limit.
    radius = isqrt(access**2 - p["yard_c"] - 1)
    assert p["gate_a"] == 0 and p["gate_b"] == 1
    gate = -p["gate_c"]

    def segment(left, right):
        lo, hi = max(left, 0), min(right, n-1)
        if lo > hi:
            return 0, 0
        count = hi - lo + 1
        distance = count * (lo + hi) // 2
        if lo <= access <= hi:
            return count - 1, distance - access
        return count, distance

    def cartons(lo, hi):
        plots = segment(lo, hi)[0]
        high = segment(max(lo, first), min(hi, last))[0]
        return (plots-high)*p["normal"] + high*p["heavy"]

    total = cartons(0, n-1)
    near = cartons(access-radius, access+radius)
    far, distance = segment(gate+1, n-1)
    return (total*p["packing"] + near*p["cart"] + (total-near)*p["truck"]
            + far*p["dispatch"] + distance*p["travel"])


def check():
    names, coefficients = schema()
    trials = 0
    for seed in range(-3, 10):
        for n in (*range(16), 17, 23, 28, 41, 73, 96, 187, 10**15):
            p = generate(seed, n)
            assert type(p) is dict and p == generate(seed, n) and set(p) == names
            assert p["n"] == n and all(type(v) is int for v in p.values())
            for key in names - {"n"}:
                assert abs(p[key]) <= (10**30 if key in coefficients else 10**6)
            expected = invoice(p)
            if n == 10**15:
                assert 0 < -p["gap_b"]//2 < -p["gate_c"] < n-1
                assert expected > 0
                continue
            got = direct(p)
            assert type(got) is int and got == expected, (seed, n)
            trials += 1

    # Twelve cart cartons, four truck cartons and dispatches at 9 and 10.
    hand = dict(n=11, gap_a=1, gap_b=-10, gap_c=25,
                band_a=-1, band_b=10, band_c=-16,
                yard_a=1, yard_b=-10, yard_c=9,
                gate_a=0, gate_b=1, gate_c=-8,
                normal=1, heavy=2, packing=10, cart=1, truck=5, dispatch=20, travel=2)
    assert direct(hand) == invoice(hand) == 12*11 + 4*15 + 38 + 40
    print(trials, "small cases passed with syntax, boundary and large-range checks")


if __name__ == "__main__":
    check()
