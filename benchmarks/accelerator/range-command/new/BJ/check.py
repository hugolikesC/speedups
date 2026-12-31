"""Verify the literal expression and an independent finite-difference sum."""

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
    (statement,) = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    (literal,) = [
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    ]
    result = literal.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)


def by_differences(params):
    # A quadratic term summed over three unit-step affine bounds gives
    # a polynomial of degree at most five. Recover it from tiny catalogues.
    row = [direct({**params, "n": k}) for k in range(7)]
    total = 0
    for degree in range(6):
        total += row[0] * comb(params["n"], degree)
        row = [later - earlier for earlier, later in zip(row, row[1:])]
    assert row == [0]
    return total


def checked_params(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and set(params) == {"n", "board", "strip"}
    assert params == generate(seed, n) and params["n"] == n
    assert all(type(v) is int for v in params.values())
    assert 8 <= params["board"] <= 36 and 21 <= params["strip"] <= 84
    return params


def main():
    check_source()
    count = 0
    for seed in range(-12, 12):
        for n in range(10):
            params = checked_params(seed, n)
            frozen = params.copy()
            literal = direct(params)
            assert params == frozen
            exact = specialist(params)
            assert params == frozen
            assert type(literal) is type(exact) is int
            assert literal == exact, (params, literal, exact)
            count += 1
    # A single square has two endpoints, needing one and two strip segments.
    assert direct({"n": 1, "board": 8, "strip": 21}) == 2 * 8 + 3 * 21
    for seed in (5, 11, 24):
        params = checked_params(seed, 10**12)
        expected = by_differences(params)
        actual = specialist(params)
        assert type(actual) is int and actual == expected, (params, actual, expected)
    print(f"Matched the source, {count} small sums and three large polynomial checks.")


if __name__ == "__main__":
    main()
