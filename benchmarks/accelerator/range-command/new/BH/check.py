"""Check syntax, literal plan totals and extrapolation to a large window."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result, = (s for s in fn.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert ast.dump(statement.value) == ast.dump(result.value)
    clauses = statement.value.args[0].generators
    assert len(clauses) == 4
    assert ast.dump(clauses[-1].iter) == ast.dump(ast.parse("range(release + delay + 1)").body[0].value)


def by_gap(params):
    # Fix the actual separation, then count the closing windows that fit.
    n = params["n"]
    total = 0
    for gap in range(2 * n - 1):
        plans = 0
        for second in range(gap, 2 * n - 1):
            for release in range(max(0, second - n + 1), min(second + 1, n)):
                plans += n - (second - release)
        total += plans * (gap - params["target"])**2
    return total * params["weight"]


def extrapolate(values, n):
    # A quadratic score summed over four affine ranges has degree at most
    # six in n. The first seven direct evaluations determine it.
    total = 0
    for k in range(7):
        total += comb(n, k) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return total


def check():
    syntax()
    for seed in range(-18, 27):
        for n in range(9):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert set(params) == {"n", "target", "weight"} and params["n"] == n
            assert all(type(x) is int and 0 <= x <= 1000000 for x in params.values())
            expected = direct(params)
            answer = specialist(params)
            assert type(answer) is int and type(expected) is int
            assert answer == expected == by_gap(params), (seed, n)
    for seed in (0, 1, 25, 44):
        large = generate(seed, 10**12)
        values = [direct(dict(large, n=i)) for i in range(8)]
        assert specialist(large) == extrapolate(values, 10**12)


if __name__ == "__main__":
    check()
