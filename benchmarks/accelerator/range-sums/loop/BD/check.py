"""Compare the wall layout count with an independent sum by middle exhibit."""

import ast
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate, specialist


def by_middle(params):
    n = params["n"]
    if not n:
        return 0
    h = params["hooks"]
    b = h + 2 * params["clips"]
    span = n - 1
    # For middle exhibit j there are j*(h*j+b)/2 left options,
    # counting each earlier work and its possible sign positions.
    # The right side replaces j by span-j. For t = j*(span-j),
    # four times the product is h*h*t*t + b*(h*span+b)*t.
    sum_t = span * (span**2 - 1) // 6
    sum_t_squared = (span**5 - span) // 30
    total = h * h * sum_t_squared + b * (h * span + b) * sum_t
    assert total % 4 == 0
    return total // 4


def main():
    assert 0 < len(SOURCE) <= 800 and all(32 <= ord(c) < 127 for c in SOURCE)
    query = ast.parse(SOURCE, mode="eval").body
    body = ast.parse(inspect.getsource(direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(body[-1].value)
    assert len(query.args[0].generators) == 3

    layouts = set()
    for seed in range(-12, 12):
        for n in range(10):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert set(params) == {"n", "hooks", "clips"} and params["n"] == n
            assert all(type(x) is int for x in params.values())
            assert 1 <= params["hooks"] <= 4 and 0 <= params["clips"] <= 2
            layouts.add((params["hooks"], params["clips"]))
            answer = specialist(params)
            assert type(answer) is int
            assert direct(params) == answer == by_middle(params), (seed, n)
    assert len(layouts) == 12

    # With two hooks and one clip, a leg spans either three or five options.
    assert direct(generate(5, 4)) == 3*3 + 3*5 + 5*3 + 3*3 == 48
    for seed in range(12):
        for n in (10**12 - 1, 10**12):
            params = generate(seed, n)
            answer = specialist(params)
            assert type(answer) is int and answer == by_middle(params)
    print("Verified syntax, 240 tiny queries, one hand example and 24 large queries")


if __name__ == "__main__":
    main()
