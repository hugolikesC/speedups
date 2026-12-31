"""Check tiny motifs directly and huge ones by two independent identities."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("tapestry_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_differences(app, seed, n, expr):
    # A row sums an affine function of block position over i+1 blocks.
    # The coefficients are affine in i, so the row is at most cubic.
    # The running total is quartic at most, including the empty prefix.
    samples = []
    for k in range(6):
        bounds, small_expr = app.generate(seed, k)
        assert bounds == ((k,), (1, 1)) and small_expr == expr
        samples.append(app.direct(bounds, small_expr))
    answer = 0
    for degree in range(5):
        answer += comb(n, degree) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    return answer


def block(expr, i, j):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return (i, j)[expr[1]]
    op, left, right = expr
    a = block(left, i, j)
    b = block(right, i, j)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    assert op == "-"
    return a - b


def by_square(n, expr):
    # Recover the bilinear block formula without unpacking the swatch.
    # The point (0,1) is used only to evaluate that polynomial.
    fixed = block(expr, 0, 0)
    row = block(expr, 1, 0) - fixed
    column = block(expr, 0, 1) - fixed
    cross = block(expr, 1, 1) - fixed - row - column

    # There are i+1 blocks in row i and n-j in column j. The two
    # triangles of the square contribute equally to sum(i*j), and
    # their common diagonal contributes the sum of squares.
    linear = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    return (fixed * comb(n + 1, 2)
            + row * (squares + linear)
            + column * (n * linear - squares)
            + cross * ((linear * linear + squares) // 2))


def main():
    app = load_application(sys.argv[1])
    single = app.generate(0, 1)
    assert solve(*single) == app.direct(*single) == 3 * 20 + 2 * 2 + 2 * 50
    rng = Random(271828)
    small = 0
    for _ in range(50):
        for n in (0, 1, rng.randrange(2, 15), rng.randrange(15, 36),
                  rng.randrange(36, 61), rng.randrange(61)):
            seed = rng.getrandbits(60)
            bounds, expr = app.generate(seed, n)
            actual = solve(bounds, expr)
            assert type(actual) is int
            assert actual == app.direct(bounds, expr) == by_square(n, expr), (seed, n)
            small += 1

    large = ((0, 10**15), (8639, 10**15 - 1), (3592, 10**12 + 3),
             (7283, 2**49 + 71), (123456789, 10**15 - 17))
    for seed, n in large:
        bounds, expr = app.generate(seed, n)
        assert bounds == ((n,), (1, 1))
        actual = solve(bounds, expr)
        assert type(actual) is int
        assert actual == by_differences(app, seed, n, expr) == by_square(n, expr), (seed, n)
    print(f"Checked the single-block example, {small} random small motifs and {len(large)} huge motifs.")


if __name__ == "__main__":
    main()
