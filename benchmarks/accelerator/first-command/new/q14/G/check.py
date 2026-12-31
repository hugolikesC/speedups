"""Check the literal cut list and its exact closed form."""

import ast
import inspect
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    literal = ast.parse(SOURCE).body[0].value
    written = ast.parse(inspect.getsource(direct)).body[0].body[-1].value
    assert ast.dump(literal) == ast.dump(written)
    loops = literal.args[0].generators
    assert len(loops) == 4
    assert [loop.target.id for loop in loops] == ["level", "row", "column", "strip"]


def extrapolate(params):
    # Summing a linear cut length over four affine ranges gives degree <= 5.
    # Six small literal totals determine the coefficients in the binomial basis.
    row = [direct(dict(params, n=k)) for k in range(6)]
    result = 0
    for degree in range(6):
        result += comb(params["n"], degree) * row[0]
        row = [b - a for a, b in zip(row, row[1:])]
    return result


def main():
    check_source()
    checks = 0
    for seed in range(-4, 36):
        for n in range(8):
            p = generate(seed, n)
            assert type(p) is dict and p.keys() == {"n", "wrap", "drop", "rise", "stagger"}
            assert p["n"] == n and all(type(v) is int and 0 <= v <= 10**6 for v in p.values())
            before = p.copy()
            expected, answer = direct(p), specialist(p)
            assert type(expected) is type(answer) is int
            assert expected == answer, (p, expected, answer)
            assert p == before == generate(seed, n)
            checks += 1
    # Each of two levels carries 1, 2, 2 and 3 strips. Their indices sum to 5.
    hand = dict(n=2, wrap=30, drop=100, rise=25, stagger=15)
    assert direct(hand) == specialist(hand) == 8 * (230 + 280) + 20 * 15
    for seed in (-2, 0, 5, 11, 37):
        for n in (10**12, 10**12-1, 10**12-3):
            p = generate(seed, n)
            assert p["n"] == n
            assert specialist(p) == extrapolate(p)
    print(checks, "small cases, a hand count and 15 large totals verified")


if __name__ == "__main__":
    main()
