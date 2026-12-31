"""Extra differential evidence for the selected integer-power kernels.

Run directly from this directory using a Python source checkout.
"""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parents[2])]
import model
from speedups.range_sum import _solve
from speedups._range_check import oracle


def run(count):
    rng = Random(491872)
    second = model.load("python", "BQ").solve
    literals = 0
    for i in range(count):
        d = 1 + i % 5
        small = i % 4 == 0
        prefix = i % 7
        bounds = []
        for k in range(d):
            if k < prefix and i % 3 == 0:
                row = (1,) + tuple(rng.randrange(9) for _ in range(k))
            else:
                n = rng.randrange(4) if small or rng.randrange(2) else rng.randrange(10**15 + 1)
                row = (n,) + tuple(rng.choice((0, 0, 1, 2, 8)) for _ in range(k))
            bounds.append(row)
        bounds = tuple(bounds)

        def leaf():
            return "var", rng.randrange(d)

        expr = rng.randint(-10**6, 10**6)
        for _ in range(rng.randrange(11 - d) if i % 2 else 10 - d):
            factor = (rng.choice(("+", "-")), leaf(), leaf()) if rng.randrange(2) else leaf()
            expr = ("*", expr, factor)
        if i % 4 == 3:
            expr = ("-", expr, ("*", leaf(), leaf()))
        model.validate(bounds, expr)
        actual = _solve(bounds, expr)
        want = oracle(bounds, expr)
        assert type(actual) is int and actual == want == second(bounds, expr), (i, bounds, expr)
        if small:
            try:
                direct = model.brute(bounds, expr, limit=2000)
            except ValueError:
                continue
            assert actual == direct
            literals += 1
    print("Compared", count, "exact values including", literals, "enumerations")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=12000)
    run(parser.parse_args().count)
