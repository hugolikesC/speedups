"""Compare literal placements and two independent large-row calculations."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("seat_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_differences(direct, bounds, expr):
    # The quadratic lag cost summed over three affine ranges has degree
    # at most five in n. Keep the same coefficients for every sample.
    n = bounds[0][0]
    values = [direct(((size,),) + bounds[1:], expr) for size in range(7)]
    answer = 0
    for degree in range(6):
        answer += comb(n, degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return answer


def by_span(bounds, expr):
    # With contestant separation s, the controller can occupy positions
    # a = 1 through s-1. The doubled lag is
    # 2*b + (p-q)*s + (p+q)*(2*a-s).
    # The last factor 2*a-s sums to zero. Its squares sum to
    # (s-1)*s*(s-2)/3. Each placement has n-s translations.
    n = bounds[0][0]
    m = n - 1
    _, left, right = expr[2]
    b = left[1] - right[1]
    p, q = left[2][1], right[2][1]
    # Sums of powers of s from 1 to m. Separation one contributes zero.
    first = m * (m + 1) // 2
    powers = (
        m,
        first,
        m * (m + 1) * (2 * m + 1) // 6,
        first * first,
        m * (m + 1) * (2 * m + 1) * (3 * m * m + 3 * m - 1) // 30,
    )
    # Sum (n-s)*(s-1)*s^k for k = 0, 1, 2.
    w0, w1, w2 = (
        (n + 1) * powers[k + 1] - n * powers[k] - powers[k + 2]
        for k in range(3)
    )
    center = 4 * b * b * w0 + 4 * b * (p - q) * w1 + (p - q) ** 2 * w2
    spread = (p + q) ** 2 * (w2 - 2 * w1)
    return (3 * center + spread) // 12


def check(workload):
    rng = Random(642331)
    for n in (0, 1, 2, 3, 4, 5):
        for seed in range(8):
            bounds, expr = workload.generate(seed, n)
            got = solve(bounds, expr)
            assert type(got) is int and got == workload.direct(bounds, expr), (seed, n)

    for _ in range(256):
        seed = rng.randrange(-1000000, 1000001)
        n = rng.randrange(32)
        bounds, expr = workload.generate(seed, n)
        expected = workload.direct(bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int and got == expected, (seed, n, got, expected)
        if n >= 3:
            assert by_span(bounds, expr) == expected, (seed, n)

    for seed, n in ((0, 10**15), (19, 10**12 + 31), (-751, 10**15 - 1), (113, 10**14 + 7)):
        bounds, expr = workload.generate(seed, n)
        predicted = by_differences(workload.direct, bounds, expr)
        independent = by_span(bounds, expr)
        assert independent == predicted, (seed, n)
        got = solve(bounds, expr)
        assert type(got) is int and got == predicted, (seed, n, got, predicted)


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
