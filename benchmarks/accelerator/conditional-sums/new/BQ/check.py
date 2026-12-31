"""Check the literal schedule against an integer count of daylight slots."""

import ast
import builtins
import inspect
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def verify_syntax():
    text = workload.SOURCE
    assert text.isascii() and len(text) <= 1024 and text.splitlines() == [text]
    source = ast.parse(text).body[0].value
    body = ast.parse(inspect.getsource(workload.direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(source) == ast.dump(body[-1].value)
    names = [node.id for node in ast.walk(source) if isinstance(node, ast.Name)]
    assert names.count("n") == 1
    params = set(names) - {"x", "sum", "range"}
    assert len(params) <= 64 and params.isdisjoint(vars(builtins))
    coefficients = set()
    conditions = [node.test for node in ast.walk(source) if isinstance(node, ast.IfExp)]
    assert len(conditions) == 3
    for condition in conditions:
        assert isinstance(condition, ast.Compare)
        right, = condition.comparators
        assert isinstance(right, ast.Constant) and right.value == 0
        group = {node.id for node in ast.walk(condition) if isinstance(node, ast.Name)} - {"x"}
        assert len(group) == 3
        coefficients.update(group)
    return params, coefficients


def budget(p):
    n = p["n"]
    assert p["sun_a"] == 4 and p["sun_b"] == 4 - 4 * n
    assert p["quiet_a"] == 1
    if n == 0:
        return 0

    # The brightness is n squared minus the squared distance from noon
    # in half-slot units. Count odd midpoint coordinates on one side.
    def side(limit):
        radius = isqrt(n * n - limit - 1) + 1
        return (n + 1 - radius) // 2

    dark = side(p["dark_c"] + 2 * n - 1)
    lit = side(p["edge_c"] + 2 * n - 2)
    assert 0 <= dark <= lit <= n // 2

    # Recover the first and last normal slots. Only the intersection
    # of quiet and dark slots qualifies for the reduction.
    total = -p["quiet_b"]
    gap = isqrt(total * total - 4 * p["quiet_c"])
    first, last = (total - gap) // 2, (total + gap) // 2
    assert first * last == p["quiet_c"] and first + last == total
    assert 0 <= first <= last < n
    reduced = min(first, dark) + min(n - 1 - last, dark)
    if n == 10**15:
        assert 0 < reduced < 2 * dark < 2 * lit < n

    lamps = p["street"] + p["crossings"]
    power = 2 * lamps * (dark * p["full_w"] + (lit - dark) * p["edge_w"])
    savings = reduced * p["street"] * (p["full_w"] - p["low_w"])
    return n * p["cabinet"] + power - savings


def check():
    names, coefficients = verify_syntax()
    for seed in range(256):
        for n in (seed, 10**15):
            p = workload.generate(seed, n)
            assert type(p) is dict and p.keys() == names and p["n"] == n
            assert p == workload.generate(seed, n)
            for name, value in p.items():
                assert type(value) is int
                if name != "n":
                    assert abs(value) <= (10**30 if name in coefficients else 10**6)
            expected = budget(p)
            if n < 256:
                actual = workload.direct(p)
                assert type(actual) is int and actual == expected, (seed, n)
    # With ten slots the second and third midpoint scores are 51 and 75.
    # Equality turns full power on at 51 and the lamps off at 75.
    p = workload.generate(11, 10)
    p.update(dark_c=51 + 1 - 20, edge_c=75 + 1 - 20)
    assert workload.direct(p) == budget(p)


if __name__ == "__main__":
    check()
    print("Checks passed.")
