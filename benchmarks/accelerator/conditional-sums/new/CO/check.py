"""Validate the literal source and independently price lengths of shelving."""

import ast
import inspect
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    tree = ast.parse(SOURCE).body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(tree) == ast.dump(function.body[-1].value)
    assert sum(isinstance(node, ast.IfExp) for node in ast.walk(tree)) == 3
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return names - {"sum", "range", "x"}


def checked_params(seed, n, names):
    p = generate(seed, n)
    assert type(p) is dict and p == generate(seed, n) and p.keys() == names
    assert p["n"] == n and 0 <= n <= 10**15
    for name, value in p.items():
        assert type(value) is int
        if name != "n":
            limit = 10**30 if name.startswith(("tier_", "gate_", "view_")) else 10**6
            assert abs(value) <= limit
    assert (p["gate_a"], p["gate_b"]) == (0, 1)
    assert (p["tier_a"], p["tier_b"]) == (0, 1)
    assert p["view_a"] == 1 and p["view_b"] % 2 == 0
    return p


def lengths(p):
    # Complete the square to obtain the inclusive horizontal reach.
    n = p["n"]
    centre = -p["view_b"] // 2
    reach = isqrt(centre**2 - p["view_c"])
    split, gate = -p["tier_c"], -p["gate_c"]
    assert 0 <= split <= n and 0 <= gate <= n

    def centimetres(left, right):
        low = max(0, min(split, right) - left)
        tall = right - left - low
        if left <= gate < right:
            if gate < split:
                low -= 1
            else:
                tall -= 1
        return (low*p["low_rows"] + tall*p["tall_rows"]) * p["bay_cm"]

    total = centimetres(0, n)
    featured = centimetres(max(0, centre-reach), min(n, centre+reach+1))
    assert 0 <= featured <= total
    return total, featured


def main():
    names = check_source()
    trials = 0
    for seed in (-37, -2, 0, 1, 4, 13, 26, 40, 41, 175, 5001):
        for n in (*range(34), 49, 84, 112):
            p = checked_params(seed, n, names)
            total, featured = lengths(p)
            expected = total * p["regular"] + featured * (p["premium"] - p["regular"])
            result = direct(p)
            assert type(result) is int and result == expected, (seed, n)
            trials += 1
        large = checked_params(seed, 10**15, names)
        total, featured = lengths(large)
        assert 0 < featured < total
    # Ten bays give thirty shelf rows after the gate is removed. Sixteen
    # of those rows fall in the premium section, from bay one through five.
    assert direct(generate(0, 10)) == 60 * (30*3 + 16*4)
    # Offset five and radius thirteen put both endpoints exactly on the circle.
    exact = generate(1, 84)
    assert (-exact["view_b"] // 2)**2 - exact["view_c"] == 144
    print(trials, "small totals, source, exact boundary and maximum parameters verified")


if __name__ == "__main__":
    main()
