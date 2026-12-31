"""Cross-check the literal panel sum, the quartic and a square grid model."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_source():
    source = workload.SOURCE
    assert type(source) is str and source.isascii() and len(source) <= 800
    assert all(" " <= char <= "~" for char in source)
    query = ast.parse(source)
    assert len(query.body) == 1 and isinstance(query.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (item for item in module.body
               if isinstance(item, ast.FunctionDef) and item.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(query.body[0].value) == ast.dump(result.value)


def grid(params):
    # Pairs with max(u,v) = r have differences -r through r exactly once.
    score = 0
    for u in range(params["n"]):
        for v in range(params["n"]):
            centre = params["offset"] + max(u, v) * params["drift"]
            error = centre + (u - v) * params["gap"]
            score += error * error
    return score


def check_small():
    for seed in range(-7, 9):
        for n in range(16):
            params = workload.generate(seed, n)
            assert type(params) is dict and set(params) == {"n", "offset", "drift", "gap"}
            assert all(type(v) is int and abs(v) <= 1000000 for v in params.values())
            assert params["n"] == n and params == workload.generate(seed, n)
            original = params.copy()
            direct = workload.direct(params)
            result = workload.specialist(params)
            assert type(direct) is int and type(result) is int
            assert direct == result == grid(original), (seed, n)
            assert params == original


def check_large(seed, n):
    params = workload.generate(seed, n)
    assert type(params["n"]) is int and params["n"] == n
    # A new grid border contributes a sum of quadratic terms over two
    # lines, hence at most a cubic. The full score has degree at most four.
    values = [grid(dict(params, n=side)) for side in range(7)]
    expected = 0
    for order in range(5):
        expected += comb(n, order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    result = workload.specialist(params)
    assert type(result) is int and result == expected, (seed, n)


def main():
    check_source()
    check_small()
    for seed, n in ((73, 10**12), (-311, 10**12 - 1), (104, 10**10 + 137)):
        check_large(seed, n)


if __name__ == "__main__":
    main()
