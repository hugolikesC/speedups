"""Check literal source identity, physical lead counts and polynomial extrapolation."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, generate, direct, specialist


def source_check():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in module.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement = fn.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(statement.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def by_position(n, slack, pitch):
    # Count how many independent pairs of extensions include each fixed
    # physical socket, starting at the connector and scanning rightward.
    total = 0
    for row in range(n):
        for x in range(5 * row + 1):
            left_choices = min(x, 2 * row) + 1
            right_choices = min(5 * row - x, 3 * row) + 1
            total += left_choices * right_choices * (slack + x * pitch)
    return total


def interpolate(samples, n):
    # The summand is linear. Each of the four sums with affine bounds
    # adds at most one degree, so six distinct sizes suffice.
    answer = 0
    for degree in range(6):
        answer += comb(n, degree) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    return answer


def check():
    source_check()
    # The two rows need 43 leads spanning 98 pitches in total.
    sample = {"n": 2, "slack": 40, "pitch": 10}
    assert direct(sample) == specialist(sample) == 2700

    for seed in range(24):
        samples = []
        fixed = generate(seed, 0)
        for n in range(8):
            params = generate(seed, n)
            assert params == dict(fixed, n=n) == generate(seed, n)
            assert params.keys() == {"n", "slack", "pitch"}
            assert all(type(x) is int and 0 <= x <= 1000000 for x in params.values())
            answer = direct(params)
            fast = specialist(params)
            assert type(answer) is type(fast) is int
            assert answer == fast == by_position(**params), params
            samples.append(answer)
        for n in (6, 7, 10**12 - 1, 10**12):
            params = generate(seed, n)
            assert params == dict(fixed, n=n)
            expected = interpolate(samples[:6], n)
            actual = specialist(params)
            assert type(actual) is int and actual == expected, (params, actual, expected)
    print("Passed source identity, 192 small trials, 48 large checks and a hand example.")


if __name__ == "__main__":
    check()
