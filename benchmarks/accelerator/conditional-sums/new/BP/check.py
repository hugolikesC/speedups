"""Compare the literal per-cabinet calculation with a supplier settlement."""

import ast
import builtins
import keyword
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def shape(node):
    """Count expression nodes and determine depth and degree."""
    if isinstance(node, ast.Name):
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
    else:
        assert isinstance(node, ast.BinOp)
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
    m, h, d = shape(left)
    n, j, e = shape(right)
    product = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
    return 1 + m + n, 1 + max(h, j), d + e if product else max(d, e)


def inspect_source():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024 and source.splitlines() == [source]
    expression = ast.parse(source, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct = next(fn for fn in module.body if isinstance(fn, ast.FunctionDef) and fn.name == "direct")
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(direct.body[-1].value) == ast.dump(expression)

    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    comp, = expression.args
    loop, = comp.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "n"
    size, depth, degree = shape(comp.elt)
    assert size <= 95 and depth <= 24 and degree <= 8

    names = {u.id for u in ast.walk(comp.elt) if isinstance(u, ast.Name)} - {"x"}
    assert all(name.isidentifier() and name[0].isalpha() and name != "n"
               and not keyword.iskeyword(name) and not hasattr(builtins, name)
               for name in names)
    assert len(names) + 1 <= 64
    tests = [u.test for u in ast.walk(comp.elt) if isinstance(u, ast.IfExp)]
    assert 2 <= len({ast.dump(t) for t in tests}) <= 5
    coefficients = set()
    for test in tests:
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert test.comparators[0].value == 0
        params = {u.id for u in ast.walk(test.left) if isinstance(u, ast.Name)} - {"x"}
        assert len(params) == 3
        coefficients.update(params)
    return names | {"n"}, coefficients


def roots(p, group):
    a, b, c = (p[group + key] for key in ("_a", "_b", "_c"))
    assert a == 1
    disc = b * b - 4 * a * c
    gap = isqrt(disc)
    assert gap * gap == disc and (gap - b) % 2 == 0
    return (-b - gap) // 2, (-b + gap) // 2


def settlement(p):
    # Count paid sets on the supplier invoice. Two equal test roots
    # identify a single free set. A qualified run earns hardware credit
    # on every cabinet, irrespective of the date it was posted.
    n = p["n"]
    left, right = roots(p, "lot")
    early, late = roots(p, "test")
    assert 0 <= left <= early <= late <= right
    paid = max(0, min(right + 1, n) - left) - sum(i < n for i in {early, late})
    assert paid >= 0
    assert p["qty_a"] == 0 and p["qty_b"] == 1
    qualifying_units = n if n >= 1 - p["qty_c"] else 0
    panels = paid * p["doors"] * p["panel_cents"]
    hardware = qualifying_units * p["doors"] * p["hinges"] * p["hinge_cents"]
    return panels + hardware


def checked_params(seed, n, names, coefficients):
    p = workload.generate(seed, n)
    assert type(p) is dict and p.keys() == names
    assert p == workload.generate(seed, n)
    assert all(type(key) is str and type(value) is int for key, value in p.items())
    assert p["n"] == n and 0 <= n <= 10**15
    for key in names - {"n"}:
        assert abs(p[key]) <= (10**30 if key in coefficients else 10**6)
    return p


def main():
    names, coefficients = inspect_source()

    # The lot covers indices 2 through 11. Sets 3 and 9 are free.
    # Cabinet twelve posts the entire first 360 cents for hinges.
    fixed = dict(doors=2, panel_cents=100, hinges=3, hinge_cents=5,
                 lot_a=1, lot_b=-13, lot_c=22,
                 test_a=1, test_b=-12, test_c=27,
                 qty_a=0, qty_b=1, qty_c=-11)
    for n, expected in ((0, 0), (11, 1400), (12, 1960), (14, 2020)):
        p = dict(fixed, n=n)
        assert workload.direct(p) == settlement(p) == expected

    for trial in range(360):
        n = (trial * 23) % 149
        p = checked_params(397 * trial + 31, n, names, coefficients)
        got = workload.direct(p)
        assert type(got) is int and got == settlement(p), trial

    outcomes = set()
    for seed in range(32):
        p = checked_params(seed, 10**15, names, coefficients)
        left, right = roots(p, "lot")
        assert 0 < left < right < p["n"] and right - left > 2
        assert settlement(p) > 0
        outcomes.add(p["n"] >= 1 - p["qty_c"])
    assert outcomes == {True, False}
    print("OK")


if __name__ == "__main__":
    main()
