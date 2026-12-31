"""Check the comprehension against an independent sum over time windows."""

import ast
import builtins
import inspect
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def shape(node):
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
    elif isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
    elif isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 10**6
        return 1, 1, 0
    else:
        assert isinstance(node, ast.Name)
        return 1, 1, int(node.id == "x")
    lsize, ldepth, ldeg = shape(left)
    rsize, rdepth, rdeg = shape(right)
    multiply = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
    return 1 + lsize + rsize, 1 + max(ldepth, rdepth), ldeg + rdeg if multiply else max(ldeg, rdeg)


def syntax():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024 and source.splitlines() == [source]
    expression = ast.parse(source).body[0].value
    function = ast.parse(inspect.getsource(workload.direct)).body[0]
    returned = function.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression) == ast.dump(returned.value)
    names = {node.id for node in ast.walk(expression) if isinstance(node, ast.Name)}
    names -= {"sum", "range", "x"}
    assert names.isdisjoint(vars(builtins))
    assert 1 <= len(names) <= 64
    size, depth, degree = shape(expression.args[0].elt)
    assert size <= 95 and depth <= 24 and degree <= 8
    tests = [x.test for x in ast.walk(expression) if isinstance(x, ast.IfExp)]
    assert len(tests) == 3
    coefficients = set()
    for test in tests:
        three = {x.id for x in ast.walk(test) if isinstance(x, ast.Name)} - {"x"}
        assert len(three) == 3
        coefficients.update(three)
    return names, coefficients


def roots(p, prefix):
    assert p[prefix + "_a"] == 1
    s = -p[prefix + "_b"]
    product = p[prefix + "_c"]
    delta = isqrt(s * s - 4 * product)
    left, right = (s - delta) // 2, (s + delta) // 2
    assert left + right == s and left * right == product
    return left, right


def independent(p):
    n, rate, peak = p["n"], p["rate"], p["peak"]
    length, remainder = divmod(peak, rate)
    assert not remainder and 8 <= length <= 60
    assert (p["rise_a"], p["rise_b"], p["rise_c"]) == (0, 1, -length)
    first, last = roots(p, "talk")
    lo, hi = roots(p, "mute")
    # Convert the closed talkback and open mute windows to half-open spans.
    talk = (first, min(n, last + 1))
    mute = (lo + 1, hi)
    assert 0 <= talk[0] <= talk[1] <= n
    assert 0 <= mute[0] <= mute[1] <= n

    def prefix(stop):
        k = min(length, stop)
        ramp = rate * rate * (k - 1) * k * (2 * k - 1) // 6
        return ramp + (stop - k) * peak * peak

    def area(a, b):
        return prefix(b) - prefix(a) if a < b else 0

    overlap = area(max(talk[0], mute[0]), min(talk[1], mute[1]))
    # Full gain everywhere, reduced gain during talkback, then mute.
    answer = 4 * prefix(n) - 3 * area(*talk) - 4 * area(*mute) + 3 * overlap
    if n == 10**15:
        assert 0 < length < talk[0] < mute[0] < mute[1] < n
        assert talk[1] < n and 0 < answer < 4 * n * peak * peak
    return answer, overlap


def check():
    names, coefficients = syntax()
    seen_overlap = set()
    for seed in range(270):
        n = seed if seed < 10 else (seed * 157) % 401
        for count in (n, 10**15):
            p = workload.generate(seed, count)
            assert type(p) is dict and p.keys() == names and p["n"] == count
            assert p == workload.generate(seed, count)
            for name, value in p.items():
                assert type(value) is int
                if name != "n":
                    assert abs(value) <= (10**30 if name in coefficients else 10**6)
            expected, overlap = independent(p)
            if count == 10**15:
                seen_overlap.add(bool(overlap))
            else:
                answer = workload.direct(p)
                assert type(answer) is int and answer == expected, (seed, count)
    assert seen_overlap == {False, True}


if __name__ == "__main__":
    check()
    print("Checks passed.")
