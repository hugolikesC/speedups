"""Cross-check the literal loop, total by tile and closed form."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement = function.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(statement.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def by_tile(n, base, rise):
    # A visit to column j allows j+1 destinations at or to its left.
    # Starting farther right gives consecutive multipliers from 1 to k.
    total = 0
    for width in range(1, 2 * n, 2):
        for j in range(width - 1):
            k = width - j - 1
            total += (base + rise * j) * (j + 1) * (k * (k + 1) // 2)
    return total


def extrapolate(n, base, rise):
    # The tile summand has degree at most four in j and width.
    # Summing over columns and then rows raises that to at most six.
    values = [by_tile(i, base, rise) for i in range(7)]
    total = 0
    for degree in range(7):
        total += comb(n, degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return total


def check():
    check_source()
    for seed in range(24):
        for n in range(10):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert params.keys() == {"n", "base", "rise"} and params["n"] == n
            assert all(type(x) is int for x in params.values())
            assert 1 <= params["base"] <= 12 and 0 <= params["rise"] <= 6
            literal, fast = direct(params), specialist(params)
            assert type(literal) is type(fast) is int
            assert literal == fast == by_tile(**params), (params, literal, fast)

    # A row of width three gives scores 1, 2 and 4 for its three moves.
    assert direct({"n": 2, "base": 1, "rise": 1}) == 7
    for n in (10**12 - 1, 10**12):
        for seed in range(8):
            params = generate(seed, n)
            expected = extrapolate(**params)
            actual = specialist(params)
            assert type(actual) is int and actual == expected, (params, actual)
    print("Source identity, 240 small cases, hand example and 16 large cases passed.")


if __name__ == "__main__":
    check()
