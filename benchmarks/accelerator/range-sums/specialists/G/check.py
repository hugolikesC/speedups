"""Cross-check the frame specialist against direct loops and two exact sums."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("frame_workload", path)
    if spec is None or spec.loader is None:
        raise ImportError("expected a Python workload file")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def differences(direct, bounds, expr):
    # Hold the geometry fixed. Summing a quadratic over three nested
    # unit-step ranges gives a polynomial in n of degree at most five.
    n = bounds[0][0]
    values = [direct(((x,),) + bounds[1:], expr) for x in range(8)]
    answer = 0
    for order in range(6):
        answer += comb(n, order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return answer


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a, b = evaluate(left, point), evaluate(right, point)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def changes(expr, x):
    # Vary one index at a time through valid nested positions. The
    # volume has no products of two different indices.
    values = [evaluate(expr, point) for point in
              ((0, 0, 0), (x, 0, 0), (x, x, 0), (x, x, x))]
    return tuple(b - a for a, b in zip(values, values[1:]))


def multiplicities(n, expr):
    # Holding i, j or k at x gives (x+1)(x+2)/2, (x+1)(n-x)
    # or (n-x)(n-x+1)/2 possible choices for the other two indices.
    # Store twice these weights in increasing powers of x.
    weights = ((2, 3, 1), (2*n, 2*n - 2, -2), (n*(n+1), -2*n - 1, 1))

    # Raw power sums over x = 0 through n-1.
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2*n - 1) // 6
    s3 = s1 * s1
    s4 = n * (n - 1) * (2*n - 1) * (3*n*n - 3*n - 1) // 30
    powers = (s1, s2, s3, s4)
    twice = 2 * comb(n + 2, 3) * evaluate(expr, (0, 0, 0))
    for weight, at_one, at_two in zip(weights, changes(expr, 1), changes(expr, 2)):
        # Each change has form u*x + v*x*x.
        v = (at_two - 2*at_one) // 2
        u = at_one - v
        assert 2*u + 4*v == at_two
        twice += sum(w * (u * powers[j] + v * powers[j+1])
                     for j, w in enumerate(weight))
    answer = twice // 2
    assert 2 * answer == twice
    return answer


def main(path):
    workload = load_workload(path)
    rng = Random(4206)
    small = [(rng.randrange(10**12), rng.randrange(21)) for _ in range(240)]
    small.extend((seed, n) for seed in range(8) for n in (0, 1, 2))
    for seed, n in small:
        bounds, expr = workload.generate(seed, n)
        actual = solve(bounds, expr)
        expected = workload.direct(bounds, expr)
        assert type(actual) is int and actual == expected, (seed, n, actual, expected)
        if n >= 3:
            assert multiplicities(n, expr) == expected, (seed, n)

    huge = ((1, 10**12), (39, 10**13 + 317), (773, 10**15 - 1), (2094, 10**15))
    for seed, n in huge:
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (1, 1), (1, 0, 1))
        actual = solve(bounds, expr)
        first = differences(workload.direct, bounds, expr)
        second = multiplicities(n, expr)
        assert type(actual) is int and actual == first == second, (seed, n, actual, first, second)
    print(f"OK, {len(small)} direct checks and {len(huge)} large cases checked two ways")


if __name__ == "__main__":
    main(sys.argv[1])
