"""Check the published comprehension and the exact booklet totals."""

import ast
import inspect
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def parameter_names():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    returned = function.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression) == ast.dump(returned.value)
    loops = expression.args[0].generators
    assert len(loops) == 2 and all(not loop.ifs for loop in loops)
    indices = {loop.target.id for loop in loops}
    assert len(indices) == 2
    names = {node.id for node in ast.walk(expression) if isinstance(node, ast.Name)}
    return names - indices - {"sum", "range"}


def from_samples(params):
    # Fix all prices and quantities. Summing a quadratic over two affine
    # loops gives a polynomial of degree at most four in the outer stop.
    # Reconstruct it from forward differences, checking two extra samples.
    values = [direct(dict(params, n=k)) for k in range(7)]
    total = 0
    for order in range(5):
        total += comb(params["n"], order) * values[0]
        values = [right - left for left, right in zip(values, values[1:])]
    assert values == [0, 0]
    return total


def main():
    names = parameter_names()
    for seed in range(24):
        for n in range(12):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == names
            assert params["n"] == n and params == generate(seed, n)
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in params.values())
            actual = specialist(params)
            expected = direct(params)
            assert type(actual) is type(expected) is int
            assert actual == expected, (seed, n, expected, actual)

    example = dict(n=2, setup=300, opening=40, growth=5, cover=20,
                   sheet_cost=5, sheets=3)
    assert direct(example) == specialist(example) == 1700 + 2100 + 1900

    for seed, n in enumerate((10**12, 10**12 - 1, 10**12 - 2)):
        params = generate(seed, n)
        actual = specialist(params)
        assert type(actual) is int and actual == from_samples(params)
    print("ASTs match. Passed 288 small cases, one hand calculation and three large cases.")


if __name__ == "__main__":
    main()
