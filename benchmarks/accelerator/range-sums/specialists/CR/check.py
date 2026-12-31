"""Check literal schedules and two independent large-schedule identities."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("chess_workload", path)
    assert spec is not None and spec.loader is not None
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    return application


def slot(expr, positions):
    """Evaluate one position without assuming a particular expression layout."""
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    left = slot(expr[1], positions)
    right = slot(expr[2], positions)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    assert expr[0] == "*"
    return left * right


def by_rank(weeks, expr):
    # Derive the clock and gap increments from three legal slots.
    opener = slot(expr, (0, 1, 0))
    next_game = slot(expr, (1, 1, 0))
    rise = next_game - opener
    handicap = slot(expr, (1, 2, 0)) - next_game
    base = opener - handicap

    # Rank r has r opponents for weeks r-1 through weeks-1. Across
    # those games the mean week is (weeks+r-2)/2 and the mean gap
    # is (r+1)/2. Sum the resulting cubic in r for 1 <= r <= weeks.
    s1 = weeks * (weeks + 1) // 2
    s2 = weeks * (weeks + 1) * (2 * weeks + 1) // 6
    s3 = s1 * s1
    games = (weeks + 1) * s1 - s2
    rank_sum = (weeks + 1) * s2 - s3
    twice = (2 * base + (weeks - 2) * rise + handicap) * games
    twice += (rise + handicap) * rank_sum
    assert 2 * (twice // 2) == twice
    return twice // 2


def by_differences(application, seed, bounds, expr):
    # Each week's cost has degree at most three. Six small cumulative
    # totals determine the quartic and check its fifth difference.
    row = []
    for size in range(6):
        small, policy = application.generate(seed, size)
        assert small == ((size,),) + bounds[1:] and policy == expr
        row.append(application.direct(small, policy))
    total = 0
    for order in range(5):
        total += comb(bounds[0][0], order) * row[0]
        row = [b - a for a, b in zip(row, row[1:])]
    assert row == [0]
    return total


def main():
    application = load_application(sys.argv[1])
    rng = Random(42079)
    # One complete cycle of policy choices, including negative seeds.
    seeds = list(range(-350, 350))
    rng.shuffle(seeds)
    policies = set()
    for seed in seeds:
        for weeks in (0, 1, rng.randint(2, 12)):
            bounds, expr = application.generate(seed, weeks)
            expected = application.direct(bounds, expr)
            actual = solve(bounds, expr)
            assert type(actual) is int and actual == expected, (seed, weeks, actual, expected)
            if weeks >= 2:
                policies.add(expr)
                assert by_rank(weeks, expr) == expected
    assert len(policies) == 700

    for seed, weeks in (
        (0, 10**12),
        (-1, 10**12 - 1),
        (319, 999999999937),
        (-70582, 123456789012),
    ):
        bounds, expr = application.generate(seed, weeks)
        actual = solve(bounds, expr)
        ranks = by_rank(weeks, expr)
        differences = by_differences(application, seed, bounds, expr)
        assert type(actual) is int and actual == ranks == differences, (
            seed, weeks, actual, ranks, differences
        )


if __name__ == "__main__":
    main()
