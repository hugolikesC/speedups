"""Check the literal loop, the closed form and a separate large extrapolation."""

import ast
import inspect
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    text = ast.parse(SOURCE)
    assert len(text.body) == 1
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(text.body[0].value) == ast.dump(function.body[-1].value)


def check_large():
    # Summing a linear expression over four affine bounds gives degree
    # at most five in n. Derive Newton coefficients from tiny direct sums
    # without using reflection, counts by panel or power sum identities.
    params = generate(107, 10**12)
    values = [direct(dict(params, n=i)) for i in range(6)]
    expected = 0
    for order in range(6):
        expected += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    actual = specialist(params)
    assert type(actual) is int and actual == expected


def main():
    check_source()
    # In three panels the left, centre and right locator occur 2, 4 and
    # 2 times. The lengths are 6, 91 and 176 millimetres respectively.
    sample = {"n": 1, "pitch": 85, "inset": 6}
    assert direct(sample) == specialist(sample) == 2 * 6 + 4 * 91 + 2 * 176
    cases = 0
    # The eight nonempty sizes span a full 19 by 13 parameter cycle.
    for n in range(9):
        for offset in range(31):
            seed = 31 * n + offset - 124
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == {"n", "pitch", "inset"}
            assert all(type(x) is int for x in params.values())
            assert params["n"] == n
            assert 0 < params["inset"] < params["pitch"] <= 1_000_000
            original = params.copy()
            literal = direct(params)
            assert params == original
            analytic = specialist(params)
            assert params == original == generate(seed, n)
            assert type(literal) is type(analytic) is int
            assert literal == analytic, (params, literal, analytic)
            if n == 0:
                assert literal == 0
            cases += 1
    check_large()
    print("Passed", cases, "small cases, source identity, manual and large checks")


if __name__ == "__main__":
    main()
