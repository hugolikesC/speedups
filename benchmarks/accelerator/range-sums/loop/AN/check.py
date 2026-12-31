"""Compare engraving travel with literal strokes and a square grid identity."""

import ast
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_syntax():
    source = workload.SOURCE
    assert len(source.encode("ascii")) <= 800
    assert source.isprintable() and source == source.strip()
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    direct = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    parsed = ast.parse(source)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    assert ast.dump(result.value) == ast.dump(parsed.body[0].value)


def by_square(params):
    # Pair a,b from 0 through n-1. At fixed max(a,b)=r the differences
    # a-b hit every offset -r through r once. Expand (a-b)^2 over the
    # square instead of counting how often any given offset occurs.
    n = params["n"]
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6
    offsets = 2 * n * second - 2 * first * first
    advance = n**2 * (n * params["stroke"] + first * params["growth"])
    advance += n * params["curve"] * offsets
    vertical = 2 * n**3 * params["lift"]
    return advance + advance + vertical


def by_samples(seed, n):
    # The mark cost is quadratic. Each affine summation increases total
    # degree by at most one, giving degree at most five in the grid size.
    values = [workload.direct(workload.generate(seed, size)) for size in range(7)]
    answer = 0
    for degree in range(6):
        answer += comb(n, degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return answer


def main():
    check_syntax()
    assert workload.direct(workload.generate(0, 2)) == 8888
    for seed in range(32):
        for n in range(9):
            params = workload.generate(seed, n)
            assert type(params) is dict and params == workload.generate(seed, n)
            assert set(params) == {"n", "stroke", "lift", "growth", "curve"}
            assert params["n"] == n
            assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
            original = params.copy()
            direct = workload.direct(params)
            closed = workload.specialist(params)
            assert type(direct) is int and type(closed) is int
            assert direct == closed == by_square(params), (seed, n)
            assert params == original
    for seed, n in ((17, 10**12), (211, 10**12 - 1), (371, 10**11 + 3)):
        params = workload.generate(seed, n)
        total = workload.specialist(params)
        assert type(total) is int
        assert total == by_square(params) == by_samples(seed, n), (seed, n)


if __name__ == "__main__":
    main()
