"""Verify syntax, parameter bounds and the independent geometric count."""

import ast
import builtins
import inspect
import keyword
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate


def check_syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    call = ast.parse(SOURCE).body[0].value
    fn = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(fn.body[-1].value)
    assert call.func.id == "sum" and len(call.args) == 1
    generator = call.args[0]
    assert isinstance(generator, ast.GeneratorExp)
    loop, = generator.generators
    assert loop.target.id == "x" and not loop.ifs
    assert loop.iter.func.id == "range" and loop.iter.args[0].id == "n"
    expr = generator.elt
    names = {v.id for v in ast.walk(expr) if isinstance(v, ast.Name)} - {"x"}
    assert "n" not in names and len(names) < 64
    for name in names:
        assert name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    tests = [v.test for v in ast.walk(expr) if isinstance(v, ast.IfExp)]
    assert len(tests) == len({ast.dump(test) for test in tests}) == 3
    coeffs = set()
    for test in tests:
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert isinstance(test.ops[0], (ast.Gt, ast.Eq))
        assert test.comparators[0].value == 0
        triple = {v.id for v in ast.walk(test.left) if isinstance(v, ast.Name)} - {"x"}
        assert len(triple) == 3
        coeffs.update(triple)
    return names | {"n"}, coeffs


def geometry(p):
    # Count columns outside the blocked interval by symmetry. On the left,
    # a column qualifies exactly when 2*x < n - 1 - horizontal reach.
    n = p["n"]
    r2 = (n - 1)**2 - p["mid_c"]
    offset2 = p["side_c"] - p["mid_c"]
    assert isqrt(r2)**2 == r2 and isqrt(offset2)**2 == offset2
    assert 0 <= offset2 <= r2
    squares = 2 * max(0, (n - isqrt(r2)) // 2)
    slots = 4 * max(0, (n - isqrt(r2 - offset2)) // 2)
    fixings = min(n, 2)
    return (squares * 4 * p["square"]
            + slots * 2 * (p["slot_w"] + p["slot_h"])
            + fixings * 2 * (p["fix_w"] + p["fix_h"]))


def main():
    names, coeffs = check_syntax()
    count = 0
    for n in (*range(32), 43, 64, 99, 150, 10**15 - 1, 10**15):
        for seed in (-37, -2, 0, 1, 6, 15, 51, 103):
            p = generate(seed, n)
            assert type(p) is dict and p == generate(seed, n)
            assert p.keys() == names and p["n"] == n
            for key, value in p.items():
                assert type(value) is int
                if key != "n":
                    assert abs(value) <= (10**30 if key in coeffs else 10**6)
            assert p["mid_a"] == p["side_a"] == 4
            assert p["mid_b"] == p["side_b"] == -4 * (n - 1)
            assert (p["end_a"], p["end_b"], p["end_c"]) == (1, 1 - n, 0)
            target = geometry(p)
            if n <= 150:
                before = p.copy()
                actual = direct(p)
                assert type(actual) is int and actual == target and p == before
                count += 1
            else:
                for row in ("mid", "side"):
                    a, b, c = (p[row + suffix] for suffix in ("_a", "_b", "_c"))
                    x = n // 2
                    assert c > 0 and a*x*x + b*x + c < 0
                assert target > 0
    # At seven columns, radius two and offset two, four squares, twelve
    # side slots and two header fixings remain. Boundary centres are excluded.
    hand = generate(0, 7)
    hand.update(mid_c=32, side_c=36, square=10, slot_w=12, slot_h=4, fix_w=10, fix_h=5)
    assert direct(hand) == geometry(hand) == 4*40 + 12*32 + 2*30 == 604
    assert generate(2, 80) != generate(3, 80)
    print(count, "small cases, hand geometry, large bounds and syntax passed")


if __name__ == "__main__":
    main()
