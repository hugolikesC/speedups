"""Check the expression and compare receipts with independent interval counts."""

import ast
import builtins
import inspect
import keyword
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    root = ast.parse(SOURCE).body[0].value
    fn = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(root)
    assert root.func.id == "sum" and len(root.args) == 1
    gen = root.args[0]
    loop, = gen.generators
    assert loop.target.id == "x" and loop.iter.func.id == "range" and not loop.ifs
    assert len(loop.iter.args) == 1 and loop.iter.args[0].id == "n"
    coeffs, prices = set(), set()

    def shape(node):
        if isinstance(node, ast.Name):
            prices.add(node.id)
            return 1, 1
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 10**6
            return 1, 1
        if isinstance(node, ast.IfExp):
            test = node.test
            assert len(test.ops) == 1 and isinstance(test.ops[0], (ast.Lt, ast.LtE, ast.GtE, ast.Eq))
            assert test.comparators[0].value == 0
            poly = test.left
            assert isinstance(poly.op, ast.Add) and isinstance(poly.left.op, ast.Add)
            square, linear = poly.left.left, poly.left.right
            assert all(isinstance(t.op, ast.Mult) for t in (square, square.left, linear))
            assert square.right.id == square.left.right.id == linear.right.id == "x"
            keys = {square.left.left.id, linear.left.id, poly.right.id}
            assert len(keys) == 3 and not keys & coeffs
            coeffs.update(keys)
            left, right = node.body, node.orelse
        else:
            assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
            left, right = node.left, node.right
        a, b = shape(left)
        c, d = shape(right)
        return a+c+1, max(b, d)+1

    count, depth = shape(gen.elt)
    assert count <= 95 and depth <= 24
    assert len(coeffs) == 12 and not coeffs & prices
    # Every arithmetic leaf is constant with respect to the session index.
    for name in prices | coeffs:
        assert name.isidentifier() and name[0].isalpha() and name not in ("x", "n")
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    assert len(coeffs | prices) < 64
    return coeffs, prices


def receipt(p):
    # The promotion roots are the first and last qualifying sessions.
    n = p["n"]
    early, rush = -p["early_c"], p["rush_c"]
    assert 0 <= early <= rush <= n
    assert (p["early_a"], p["early_b"], p["rush_a"], p["rush_b"]) == (0, 1, 0, -1)
    assert p["offer_a"] == -1
    centre = p["offer_b"]
    gap = isqrt(centre*centre + 4*p["offer_c"])
    first, last = (centre-gap)//2, (centre+gap)//2
    assert first + last == centre and first * last == -p["offer_c"]
    assert 0 <= first <= last <= max(0, n-1)
    assert (p["waiver_a"], p["waiver_b"], p["waiver_c"]) == (1, -max(0, n-1), 0)

    # Exactly the interior sessions pay the fee. Start at full pair price
    # in each tier and subtract one half fare per discounted companion.
    total = max(0, n-2) * p["order_fee"]
    bands = ((0, early, p["early_half"]), (early, rush, p["regular_half"]),
             (rush, n, p["rush_half"]))
    for start, stop, half in bands:
        discounted = max(0, min(stop, last+1) - max(start, first))
        total += 4 * (stop-start) * half - discounted * half
    return total


def main():
    coeffs, prices = syntax()
    small = 0
    for n in (*range(41), 68, 151, 10**15-1, 10**15):
        for seed in (-317, -1, 0, 5, 33, 1008):
            p = generate(seed, n)
            assert type(p) is dict and p.keys() == coeffs | prices | {"n"}
            assert p == generate(seed, n) and p["n"] == n
            assert all(type(v) is int for v in p.values())
            assert all(abs(p[key]) <= 10**30 for key in coeffs)
            assert all(abs(p[key]) <= 10**6 for key in prices)
            assert 0 < p["rush_half"] < p["early_half"] < p["regular_half"]
            expected = receipt(p)
            if n <= 151:
                answer = direct(p)
                assert type(answer) is int and answer == expected
                small += 1
            else:
                assert 0 < -p["early_c"] < p["rush_c"] < n
                assert p["offer_c"] < 0 and expected > 0

    # Seven sessions. The offer covers sessions 1, 2 and 3 across two tiers.
    example = dict(n=7, regular_half=2000, early_half=1700, rush_half=1400,
                   order_fee=200, early_a=0, early_b=1, early_c=-2,
                   rush_a=0, rush_b=-1, rush_c=6, offer_a=-1, offer_b=4,
                   offer_c=-3, waiver_a=1, waiver_b=-6, waiver_c=0)
    hand = 6800 + 5300 + 2*6200 + 2*8200 + 5600
    assert direct(example) == receipt(example) == hand
    assert generate(3, 80) != generate(4, 80)
    print(small, "small comparisons, syntax, hand bill and parameter limits passed")


if __name__ == "__main__":
    main()
