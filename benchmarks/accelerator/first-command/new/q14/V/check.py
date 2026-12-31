"""Verify the literal expression and the closed form."""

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
    literal = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(literal) == ast.dump(function.body[-1].value)


def by_diagonals(params):
    # In an s by s square there are s - abs(s - m) locations with m
    # sections. A row with m sections needs m basic strips and one
    # additional seat pitch per pair of sections.
    pitch = params["pitch"]
    strip = params["seats"] * pitch + 2 * params["fold"]
    samples = [0]
    for s in range(1, 6):
        kit = sum((s - abs(s - m)) * (m * strip + comb(m, 2) * pitch)
                  for m in range(1, 2 * s))
        samples.append(samples[-1] + kit)

    # Row length is quadratic in the two coordinates. Summation over
    # the square raises the degree by at most two and over sizes by one.
    # Newton's formula therefore terminates exactly at order five.
    result = 0
    for order in range(6):
        result += samples[0] * comb(params["n"], order)
        samples = [b - a for a, b in zip(samples, samples[1:])]
    return result


def check():
    check_source()
    # The first two kits contain nine sections and five extra seats.
    hand = {"n": 2, "seats": 4, "pitch": 500, "fold": 20}
    assert direct(hand) == specialist(hand) == 20860
    for seed in range(-5, 19):
        for n in range(10):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert params.keys() == {"n", "seats", "pitch", "fold"}
            assert all(type(v) is int for v in params.values())
            assert params["n"] == n
            assert all(0 < params[k] <= 1000000 for k in ("pitch", "seats", "fold"))
            expected, actual = direct(params), specialist(params)
            assert type(actual) is type(expected) is int
            assert actual == expected == by_diagonals(params)

    huge = generate(83, 10**12)
    assert huge["n"] == 10**12
    assert specialist(huge) == by_diagonals(huge)


if __name__ == "__main__":
    check()
