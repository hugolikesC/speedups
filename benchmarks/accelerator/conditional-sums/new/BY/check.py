"""Check the formula against counts of integer points inside viewing circles."""

import ast
import builtins
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def shape(node):
    """Return the number of nodes, depth and degree after substitution."""
    if isinstance(node, ast.Name):
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
        multiply = False
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
        multiply = isinstance(node.op, ast.Mult)
    lc, lh, ld = shape(left)
    rc, rh, rd = shape(right)
    return 1 + lc + rc, 1 + max(lh, rh), ld + rd if multiply else max(ld, rd)


def source_contract():
    text = workload.SOURCE
    assert type(text) is str and len(text.encode("ascii")) <= 1024
    assert text.splitlines() == [text]
    source, = ast.parse(text).body
    call = source.value
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(function.body[-1].value) == ast.dump(call)
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    loop, = generator.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    limit, = loop.iter.args
    assert limit.id == "n"
    body = generator.elt
    count, depth, degree = shape(body)
    assert count <= 95 and depth <= 24 and degree <= 8
    names = {v.id for v in ast.walk(body) if isinstance(v, ast.Name)} - {"x"}
    assert "n" not in names
    for name in names:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not iskeyword(name) and not hasattr(builtins, name)
    coefficients = set()
    tests = [node.test for node in ast.walk(body) if isinstance(node, ast.IfExp)]
    assert 2 <= len({ast.dump(test) for test in tests}) == len(tests) <= 5
    for test in tests:
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert isinstance(test.ops[0], (ast.Lt, ast.LtE, ast.Eq, ast.NotEq, ast.GtE, ast.Gt))
        zero, = test.comparators
        assert isinstance(zero, ast.Constant) and type(zero.value) is int and zero.value == 0
        poly = test.left
        assert isinstance(poly.op, ast.Add) and isinstance(poly.left.op, ast.Add)
        square, linear = poly.left.left, poly.left.right
        assert all(isinstance(term.op, ast.Mult) for term in (square, square.left, linear))
        assert square.right.id == square.left.right.id == linear.right.id == "x"
        group = {square.left.left.id, linear.left.id, poly.right.id}
        assert len(group) == 3 and group <= names
        coefficients.update(group)
    return names | {"n"}, coefficients


def geometric_total(p):
    # Complete the squares. The outer circle excludes equality, so an
    # integer squared distance must fall at least one below its limit.
    n = p["n"]
    centre = -p["core_b"] // 2
    assert p["core_a"] == p["ring_a"] == 1
    assert p["core_b"] == p["ring_b"] == -2 * centre

    def count(radius):
        first = max(0, centre - radius)
        stop = min(n, centre + radius + 1)
        return max(0, stop - first)

    inner = count(isqrt(centre**2 - p["core_c"]))
    outer = count(isqrt(centre**2 - p["ring_c"] - 1))
    assert 0 <= inner <= outer <= n
    if n >= 100:
        assert 0 < inner < outer < n
    total = (inner * p["feature_mm"] + (outer - inner) * p["middle_mm"]
             + (n - outer) * p["standard_mm"])

    # Account for the doorway in matched offsets. At most four pairs
    # exist even for the maximum horizon, and an end may clip a pair.
    fall, peak, door = p["fall_mm"], p["peak_mm"], p["door"]
    radius = isqrt(peak // fall)
    assert 2 <= radius <= 5 and peak == fall * radius**2
    assert (p["entry_a"], p["entry_b"], p["entry_c"]) == (-1, 2*door, radius**2 - door**2)
    assert 0 <= door <= min(5, max(0, n - 1))
    if n:
        total += peak
        for d in range(1, radius):
            copies = (door >= d) + (door + d < n)
            total += copies * fall * (radius**2 - d**2)
    return total


def boundary_example():
    # Bench opposite joint 12, at depth 12. The two circles have radii
    # 13 and 15. Their horizontal reaches are exactly 5 and 9 metres.
    p = workload.generate(1, 25)
    p.update(core_b=-24, core_c=119, ring_b=-24, ring_c=63,
             feature_mm=100, middle_mm=60, standard_mm=30,
             door=1, peak_mm=8, fall_mm=2, entry_b=2, entry_c=3)
    # Eleven feature joints, six middle joints, eight ordinary joints.
    expected = 11 * 100 + 6 * 60 + 8 * 30 + 6 + 8 + 6
    assert workload.direct(p) == geometric_total(p) == expected


def main():
    names, coefficients = source_contract()
    boundary_example()
    for seed in range(24):
        for n in (0, 1, 2, 3, 4, 5, 8, 11, 18, 25, 48, 73, 100, 147, 251, 10**15):
            p = workload.generate(seed, n)
            assert type(p) is dict and set(p) == names and p["n"] == n
            assert all(type(key) is str and type(value) is int for key, value in p.items())
            for key in names - {"n"}:
                assert abs(p[key]) <= (10**30 if key in coefficients else 1_000_000)
            assert p == workload.generate(seed, n)
            assert 0 < p["standard_mm"] < p["middle_mm"] < p["feature_mm"]
            expected = geometric_total(p)
            assert 0 <= expected <= 210 * n
            if n <= 251:
                actual = workload.direct(p)
                assert type(actual) is int and actual == expected
            else:
                assert p["core_a"] != 0 and expected > n * p["standard_mm"]


if __name__ == "__main__":
    main()
