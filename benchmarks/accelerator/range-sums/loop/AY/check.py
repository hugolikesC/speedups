"""Check the literal comprehension and a separate square-grid calculation."""

import ast
import inspect
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    formula = ast.parse(SOURCE, mode="eval").body
    definition = ast.parse(inspect.getsource(direct)).body[0]
    returned = definition.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(formula) == ast.dump(returned.value)
    assert len(list(ast.walk(formula.args[0].elt))) <= 50


def square_grid(params, size):
    # Pairs with max(a,b)=t have differences -t through t exactly once.
    # These are the lateral indices on tier t, in a different order.
    total = 0
    for a in range(size):
        for b in range(size):
            x = params["pitch"] * (a - b)
            y = params["front"] + params["tread"] * max(a, b)
            total += x * x + y * y
    return total * params["mass"]


def extrapolate(params):
    # Summing the quadratic cost over a linearly growing tier gives
    # a cubic in the tier number. The full sum has degree at most four.
    values = [square_grid(params, size) for size in range(6)]
    answer = 0
    for degree in range(5):
        answer += comb(params["n"], degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return answer


def check():
    check_source()
    # The spindle passes through the second row, then the first, then
    # sits in front of both. The lateral squared distances total 28800.
    for front, moment in ((-50, 3130000), (0, 3630000), (50, 6130000)):
        params = {"n": 2, "mass": 100, "pitch": 120, "front": front, "tread": 50}
        assert direct(params) == specialist(params) == moment

    for seed in range(16):
        for n in range(16):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert type(params) is dict
            assert set(params) == {"n", "mass", "pitch", "front", "tread"}
            assert all(type(value) is int for value in params.values())
            assert params["n"] == n
            assert all(abs(value) <= 1000000 for name, value in params.items() if name != "n")
            expected = square_grid(params, n)
            loop = direct(params)
            actual = specialist(params)
            assert type(loop) is int and type(actual) is int
            assert loop == actual == expected, (seed, n, loop, actual, expected)
            assert extrapolate(params) == expected

    for seed, n in ((7, 10**12), (99, 10**12 - 1), (501, 10**11 + 7)):
        params = generate(seed, n)
        assert params["n"] == n
        actual = specialist(params)
        assert type(actual) is int and actual == extrapolate(params), (seed, n)


if __name__ == "__main__":
    check()
