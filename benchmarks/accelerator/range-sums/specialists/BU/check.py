"""Check against direct walks, binomial counts and size extrapolation."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(filename):
    spec = importlib.util.spec_from_file_location("stadium_workload", filename)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def distance(expr, position):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return position[expr[1]]
    left = distance(expr[1], position)
    right = distance(expr[2], position)
    if expr[0] == "+":
        return left + right
    if expr[0] == "*":
        return left * right
    raise AssertionError(expr)


def count_steps(n, expr):
    # Recover step lengths by evaluating the walk at four positions.
    entrance = distance(expr, (0, 0, 0))
    concourse = distance(expr, (1, 0, 0)) - entrance
    aisle = distance(expr, (0, 1, 0)) - entrance
    across = distance(expr, (0, 0, 1)) - entrance

    # Row r has 2+r seats. Together they take r*(r+2) aisle steps
    # and C(r+2,2) steps across. Sum the binomial coefficients by
    # the largest chosen element. Each section repeats these counts.
    seats = 2 * n + comb(n, 2)
    aisle_steps = 3 * comb(n, 2) + 2 * comb(n, 3)
    across_steps = comb(n + 2, 3)
    concourse_steps = comb(n, 2) * seats
    return (entrance * seats * n + concourse * concourse_steps
            + aisle * aisle_steps * n + across * across_steps * n)


def extrapolate(workload, seed, n, expr):
    # Each affine summation raises the total degree by at most one.
    # The linear walk therefore gives a polynomial of degree at most four.
    samples = []
    for size in range(5):
        bounds, small_expr = workload.generate(seed, size)
        assert bounds == ((size,), (size, 0), (2, 0, 1))
        assert small_expr == expr
        samples.append(workload.direct(bounds, small_expr))
    coefficients = []
    while samples:
        coefficients.append(samples[0])
        samples = [y - x for x, y in zip(samples, samples[1:])]

    def predict(size):
        return sum(term * comb(size, degree)
                   for degree, term in enumerate(coefficients))

    assert predict(9) == workload.direct(*workload.generate(seed, 9))
    return predict(n)


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(438910)
    sizes = [0, 1] * 16 + [rng.randrange(2, 17) for _ in range(224)]
    for n in sizes:
        seed = rng.randrange(10**9)
        bounds, expr = workload.generate(seed, n)
        expected = workload.direct(bounds, expr)
        answer = solve(bounds, expr)
        assert type(answer) is int
        assert answer == expected == count_steps(n, expr), (seed, n, answer, expected)

    large = ((0, 10**15), (1, 10**15 - 1), (39047, 10**12 + 17),
             (871056, 4 * 10**14), (1270061, 10**13 + 12345))
    for seed, n in large:
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (n, 0), (2, 0, 1))
        by_steps = count_steps(n, expr)
        by_samples = extrapolate(workload, seed, n, expr)
        answer = solve(bounds, expr)
        assert type(answer) is int and answer > 2**63
        assert answer == by_steps == by_samples, (seed, n, answer, by_steps, by_samples)
    print("Verified", len(sizes), "small layouts and", len(large), "large layouts.")


if __name__ == "__main__":
    main()
