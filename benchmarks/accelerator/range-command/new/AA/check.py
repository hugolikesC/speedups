"""Check proof distances by small sums and independent extrapolation."""

import ast
import inspect
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    assert isinstance(statement, ast.Expr) and isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    assert len(statement.value.args[0].generators) == 3


def check_params(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "first_mm", "pitch_mm"}
    assert all(type(x) is int for x in params.values())
    assert params["n"] == n
    assert 0 < params["first_mm"] <= 1000000
    assert 0 < params["pitch_mm"] <= 1000000
    return params


def extrapolate(params):
    # The distance is linear in the gutter number. Each of the three
    # sums to an affine stop raises the polynomial degree by at most one.
    # The Newton series thus ends after the fourth difference.
    samples = [direct(dict(params, n=k)) for k in range(6)]
    total = 0
    for degree in range(5):
        total += comb(params["n"], degree) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    return total


def main():
    check_source()
    # Gutters at 36, 68 and 100 mm. The three sheets have one, two
    # and three gutters respectively. Every movement includes the return.
    hand = check_params(0, 2)
    assert direct(hand) == specialist(hand) == 72 + 208 + 408
    for seed in range(-17, 440, 23):
        for n in range(13):
            params = check_params(seed, n)
            answer = specialist(params)
            assert type(answer) is int and answer == direct(params), (seed, n)
    for seed, n in ((0, 10**12), (467, 10**12 - 1), (199, 2**39 + 1)):
        params = check_params(seed, n)
        answer = specialist(params)
        assert type(answer) is int and answer == extrapolate(params)
    print("Checked source identity, one hand calculation, 260 small trials and three large sizes.")


if __name__ == "__main__":
    main()
