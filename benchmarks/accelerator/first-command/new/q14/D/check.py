"""Check the literal expression, whole-sail arithmetic and large catalogues."""

import ast
from inspect import getsource
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and len(SOURCE.encode("ascii")) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(getsource(direct)).body[0]
    assert ast.dump(expression) == ast.dump(function.body[-1].value)


def check_input(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "pitch", "head", "trim", "gain", "flare"}
    assert all(type(v) is int for v in params.values())
    assert params["n"] == n and 0 <= n <= 10**12
    assert all(0 < v <= 1_000_000 for key, v in params.items() if key != "n")
    return params


def by_differences(params):
    # Compute each of four grades from the top and bottom of intact sails.
    # Twice the area avoids division until the very end.
    grades = []
    for g in range(4):
        top = params["head"] + g * params["gain"] + 2 * params["trim"]
        doubled = 0
        for rows in range(g + 1, 2 * g + 2):
            bottom = top + 2 * rows * params["flare"]
            doubled += (top + bottom) * rows * params["pitch"]
        grades.append(doubled)

    # Each sail has a quadratic area in grade and row count. Summation over
    # affine row limits gives a cubic in g. Each forward difference of order
    # j contributes its initial value times C(n,j+1) to the catalogue total.
    total = 0
    for order in range(4):
        total += comb(params["n"], order + 1) * grades[0]
        grades = [b - a for a, b in zip(grades, grades[1:])]
    assert total % 2 == 0
    return total // 2


def main():
    check_source()
    # The three sails have mean widths 72, 94, 110 and heights 105, 210, 315.
    example = check_input(0, 2)
    assert direct(example) == specialist(example) == 61_950
    for seed in range(-12, 13):
        for n in range(10):
            params = check_input(seed, n)
            original = params.copy()
            literal = direct(params)
            assert params == original
            formula = specialist(params)
            assert params == original
            assert type(literal) is int and type(formula) is int
            assert literal == formula == by_differences(params), (seed, n)

    for seed, n in ((-31, 10**12), (16, 10**12 - 1), (77, 999_999_999_937)):
        params = check_input(seed, n)
        total = specialist(params)
        assert type(total) is int and total == by_differences(params)
        assert total > 2**63


if __name__ == "__main__":
    main()
