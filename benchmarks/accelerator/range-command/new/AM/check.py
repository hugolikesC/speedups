"""Check the literal program and independently extrapolate small totals."""

import ast
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert len(SOURCE.splitlines()) == 1
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in module.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    actual = fn.body[-1]
    assert isinstance(actual, ast.Return)
    literal = ast.parse(SOURCE).body[0].value
    assert ast.dump(actual.value) == ast.dump(literal)


def parameters(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "base", "extra"}
    assert all(type(value) is int for value in params.values())
    assert params["n"] == n and 0 <= n <= 10**12
    assert 1 <= params["base"] <= 8 and 1 <= params["extra"] <= 3
    return params


def check_small(params):
    before = params.copy()
    expected = direct(params)
    actual = specialist(params)
    assert type(expected) is int and type(actual) is int
    assert params == before and expected == actual, (before, expected, actual)


def by_differences(params):
    # An affine summand gains at most one degree at each of three sums
    # with affine bounds. Five literal totals determine the quartic.
    row = [direct({**params, "n": i}) for i in range(6)]
    result = 0
    for degree in range(5):
        result += comb(params["n"], degree) * row[0]
        row = [b - a for a, b in zip(row, row[1:])]
    assert row == [0]
    return result


def check():
    check_source()
    count = 0
    for n in range(10):
        for base in range(1, 9):
            for extra in range(1, 4):
                check_small({"n": n, "base": base, "extra": extra})
                count += 1
        for seed in range(20):
            check_small(parameters(seed, n))
            count += 1

    for seed in range(8):
        large = parameters(seed, 10**12)
        value = specialist(large)
        assert type(value) is int and value == by_differences(large)
    print(f"Verified the source, {count} small comparisons and 8 large checks")


if __name__ == "__main__":
    check()
