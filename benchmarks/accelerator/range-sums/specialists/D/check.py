"""Compare small runs directly and large runs by finite differences."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def literal(expr, i, j):
    """Interpret the layout tree independently of its field offsets."""
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return (i, j)[expr[1]]
    op, left, right = expr
    a = literal(left, i, j)
    b = literal(right, i, j)
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def from_differences(bounds, expr):
    (n,), (first, step) = bounds
    # Hold the actual large instance's layout fixed. Each area is quadratic,
    # so the two affine sums give a polynomial of degree at most four in n.
    samples = [0]
    for i in range(6):
        area = sum(literal(expr, i, j) for j in range(first + step * i))
        samples.append(samples[-1] + area)
    result = 0
    for k in range(5):
        result += comb(n, k) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0, 0]
    return result


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)

    rng = Random(42817)
    sizes = [0, 1] * 8 + [rng.randrange(33) for _ in range(240)]
    for n in sizes:
        seed = rng.getrandbits(64)
        args = workload.generate(seed, n)
        expected = workload.direct(*args)
        answer = solve(*args)
        assert type(answer) is int and answer == expected, (seed, n, answer, expected)

    large = (10**12 + 37, 2**49, 10**15 - 1, 10**15)
    for n in large:
        for _ in range(4):
            seed = rng.getrandbits(64)
            args = workload.generate(seed, n)
            expected = from_differences(*args)
            answer = solve(*args)
            assert type(answer) is int and answer == expected, (seed, n, answer, expected)
    print(f"Passed {len(sizes)} direct checks and {4 * len(large)} large checks.")


if __name__ == "__main__":
    main()
