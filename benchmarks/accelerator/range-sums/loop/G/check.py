"""Check the literal query and verify large catalogues without rendering them."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_source():
    source = workload.SOURCE
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct = next(node for node in module.body
                  if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(direct.body[-1], ast.Return)
    literal = ast.parse(source, mode="eval").body
    assert ast.dump(literal) == ast.dump(direct.body[-1].value)


def by_span(params):
    # Hold the source span s fixed. It has n-s possible placements.
    # If the first shot lasts t frames, the error is (r*s-e) - (r+1)*t
    # for t from 1 through s-1. Sum this square using sums of t and t*t.
    n, r, e = params["n"], params["stretch"], params["extra"]
    if n == 0:
        return 0
    # Sums of 1, s, ..., s^4 over s = 1 through n-1.
    first = (n - 1) * n // 2
    powers = (n - 1, first, (n - 1) * n * (2*n - 1) // 6, first * first,
              (n - 1) * n * (2*n - 1) * (3*n*n - 3*n - 1) // 30)
    # w_j sums (n-s)*(s-1)*s^j over all spans.
    w0, w1, w2 = ((n + 1)*powers[j+1] - powers[j+2] - n*powers[j]
                  for j in range(3))
    sixfold = (6 * (r*r*w2 - 2*r*e*w1 + e*e*w0)
               - 6 * (r + 1) * (r*w2 - e*w1)
               + (r + 1)**2 * (2*w2 - w1))
    answer = sixfold // 6
    assert 6 * answer == sixfold
    return answer


def extrapolate(small, n):
    # Three sums with linear stops raise the quadratic's degree by at
    # most three. Six initial totals suffice, with two more as checks.
    values = small[:8]
    result = 0
    for k in range(6):
        result += values[0] * comb(n, k)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return result


def main():
    check_source()
    small_count = large_count = 0
    for seed in range(32):
        preset = workload.generate(seed, 0)
        values = []
        for n in (*range(8), 9, 12, 16):
            params = workload.generate(seed, n)
            assert type(params) is dict and set(params) == {"n", "stretch", "extra"}
            assert all(type(x) is int for x in params.values())
            assert params == dict(preset, n=n)
            assert 1 <= params["stretch"] <= 3 and -12 <= params["extra"] <= 24
            actual = workload.specialist(params)
            direct = workload.direct(params)
            assert type(actual) is type(direct) is int
            assert actual == direct == by_span(params), (seed, params, actual, direct)
            values.append(direct)
            small_count += 1
        for n in (10**12 - 1, 10**12):
            params = workload.generate(seed, n)
            assert params == dict(preset, n=n)
            actual = workload.specialist(params)
            assert type(actual) is int and actual == by_span(params) == extrapolate(values, n)
            large_count += 1
    print(f"OK, {small_count} direct comparisons and {large_count} large cases verified two ways")


if __name__ == "__main__":
    main()
