"""Recover tour windows from their integer roots and count disjoint groups."""

import ast
import inspect
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    literal = ast.parse(SOURCE).body[0].value
    written = ast.parse(inspect.getsource(direct)).body[0].body[-1].value
    assert ast.dump(literal) == ast.dump(written)
    assert sum(isinstance(node, ast.IfExp) for node in ast.walk(literal)) == 3
    return {node.id for node in ast.walk(literal) if isinstance(node, ast.Name)} - {"sum", "range", "x"}


def parameters(names, seed, n):
    p = generate(seed, n)
    assert type(p) is dict and p.keys() == names and p == generate(seed, n)
    assert p["n"] == n and 0 <= n <= 10**15
    for name, value in p.items():
        assert type(value) is int
        if name != "n":
            assert abs(value) <= (10**30 if "_" in name else 10**6)
    return p


def roots(p, group, sign):
    a, b, c = (p[group + suffix] for suffix in ("_a", "_b", "_c"))
    assert a == sign
    d = b*b - 4*a*c
    gap = isqrt(d)
    assert gap*gap == d
    left, right = sorted(((-b-gap) // (2*a), (-b+gap) // (2*a)))
    assert 0 <= left <= right <= p["n"]
    assert a * left * right == c and -a * (left + right) == b
    return left, right


def counts(p):
    n = p["n"]
    private = {k for k in roots(p, "slot", 1) if k < n}
    first, last = roots(p, "room", 1)
    arrival, departure = roots(p, "wave", -1)
    # Use half-open intervals for the two windows and subtract their overlap.
    end = min(n, last + 1)
    start = arrival + 1
    rooms = end - first
    overlap = max(0, min(end, departure) - max(first, start))
    busy = max(0, departure - start) - overlap
    for k in private:
        if first <= k < end:
            rooms -= 1
        elif start <= k < departure:
            busy -= 1
    ordinary = n - len(private) - rooms - busy
    assert min(ordinary, rooms, busy) >= 0
    return len(private), rooms, busy, ordinary


def main():
    names = syntax()
    checks = 0
    for seed in (-17, 0, 1, 2, 5, 11, 13, 20, 48, 79, 193):
        for n in range(41):
            p = parameters(names, seed, n)
            charters, rooms, busy, ordinary = counts(p)
            expected = (charters * p["charter"] + rooms * p["gallery"]
                        + (busy + ordinary) * p["regular"] + busy * p["extra"])
            value = direct(p)
            assert type(value) is int and value == expected, (seed, n, value, expected)
            checks += 1
        large = parameters(names, seed, 10**15)
        assert min(counts(large)) > 0
        assert large["gallery"] < large["regular"] < large["regular"] + large["extra"] < large["charter"]
    # Slot eleven is private despite also falling in the gallery window.
    hand = generate(0, 20)
    assert counts(hand) == (2, 5, 4, 9)
    assert direct(hand) == 2*24 + 5*5 + 4*14 + 9*10
    print(checks, "small totals, hand count, syntax and maximum parameters verified")


if __name__ == "__main__":
    main()
