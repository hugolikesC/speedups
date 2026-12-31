"""Verify the literal source and count demand tiers by interval length."""

import ast
from inspect import getsource
from math import isqrt
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, generate


def source_names():
    assert SOURCE.isascii() and len(SOURCE) <= 1024 and len(SOURCE.splitlines()) == 1
    stored = ast.parse(SOURCE).body[0].value
    definition = getsource(direct)
    literal = ast.parse(definition).body[0].body[-1].value
    assert ast.dump(stored) == ast.dump(literal)
    assert ast.get_source_segment(definition, literal) == SOURCE
    tests = [node.test for node in ast.walk(stored) if isinstance(node, ast.IfExp)]
    assert len(tests) == 3
    coefficients = set()
    for test in tests:
        names = {v.id for v in ast.walk(test) if isinstance(v, ast.Name)} - {"x"}
        assert len(names) == 3
        coefficients.update(names)
    fields = {v.id for v in ast.walk(stored) if isinstance(v, ast.Name)}
    return fields - {"sum", "range", "x"}, coefficients


def exact_root(value):
    root = isqrt(value)
    assert root * root == value
    return root


def reference(p):
    # Complete the square to recover inclusive weekly demand intervals.
    assert p["curve"] == -1 and p["trend"] % 2 == 0
    center = p["trend"] // 2
    outer = exact_root(center**2 + p["busy_c"])
    inner = exact_root(center**2 + p["rush_c"]) - 1
    assert 0 <= inner <= outer

    # The two integer roots include both weeks of transition.
    assert p["delay_a"] == 1
    total = -p["delay_b"]
    width = exact_root(total**2 - 4 * p["delay_c"])
    assert (total - width) % 2 == 0
    first, last = (total - width) // 2, (total + width) // 2

    def demand(left, right):
        left, right = max(left, 0), min(right, p["n"] - 1)

        def size(radius):
            start = max(left, center - radius)
            finish = min(right, center + radius)
            return max(0, finish - start + 1)

        ordinary = max(0, right - left + 1) - size(outer)
        shoulder = size(outer) - size(inner)
        return ordinary * p["usual"] + shoulder * p["busy"] + size(inner) * p["rush"]

    if p["n"] >= 52:
        assert 0 < center - outer and first > 0 and center < p["n"]
        assert demand(0, 0) == p["usual"] < demand(center, center) == p["rush"]
    return p["cover"] * demand(0, p["n"] - 1) + p["extra"] * demand(first, last)


def main():
    fields, coefficients = source_names()
    # Two ordinary weeks, four shoulder weeks, three rush weeks.
    # The delay adds cover for one rush and one shoulder week.
    example = dict(n=9, usual=8, busy=13, rush=21, cover=2, extra=1,
                   curve=-1, trend=8, busy_c=-7, rush_c=-12,
                   delay_a=1, delay_b=-11, delay_c=30)
    assert direct(example) == 296 == reference(example)

    sizes = (0, 1, 2, 3, 4, 7, 12, 13, 26, 51, 52, 53, 104, 157, 10**15)
    for n in sizes:
        for seed in range(18):
            p = generate(seed, n)
            assert type(p) is dict and p.keys() == fields and p["n"] == n
            assert p == generate(seed, n)
            for key, value in p.items():
                assert type(key) is str and type(value) is int
                limit = 10**15 if key == "n" else 10**30 if key in coefficients else 10**6
                assert abs(value) <= limit
            expected = reference(p)
            if n <= 157:
                actual = direct(p)
                assert type(actual) is int and actual == expected
            else:
                assert n * p["usual"] <= expected <= n * (p["cover"] + p["extra"]) * p["rush"]
    print("All checks passed.")


if __name__ == "__main__":
    main()
