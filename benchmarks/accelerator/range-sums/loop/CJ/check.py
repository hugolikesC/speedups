"""Check the literal hiking calculation and its closed form."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and text.isprintable() and len(text) <= 800
    source = ast.parse(text)
    assert len(source.body) == 1 and isinstance(source.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in direct.body if isinstance(node, ast.Return))
    assert ast.dump(result.value) == ast.dump(source.body[0].value)
    used = {node.id for node in ast.walk(result.value) if isinstance(node, ast.Name)}
    return used - {"sum", "range", "outing", "leg"}


def by_differences(params):
    # Each new outing adds a cubic in its index. Thus the cumulative
    # distance has degree at most four. Keep the route and roster fixed.
    values = [workload.direct(dict(params, n=k)) for k in range(7)]
    total = 0
    for degree in range(5):
        total += comb(params["n"], degree) * values[0]
        values = [y - x for x, y in zip(values, values[1:])]
    assert values == [0, 0]
    return total


def check():
    names = check_source()
    example = dict(n=3, walkers=8, joiners=2, first_m=500, extra_m=20)
    hand = 8 * 1000 + 10 * 2040 + 12 * 3120
    assert workload.direct(example) == workload.specialist(example) == hand == 65840

    increments = set()
    for seed in range(-8, 16):
        for n in range(12):
            params = workload.generate(seed, n)
            assert type(params) is dict and params.keys() == names
            assert params["n"] == n and params == workload.generate(seed, n)
            assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
            increments.add(params["joiners"])
            original = params.copy()
            expected = workload.direct(params)
            got = workload.specialist(params)
            assert params == original
            assert type(got) is int and type(expected) is int
            assert got == expected, (params, got, expected)
    assert increments == {0, 1, 2, 3}

    for seed, n in ((0, 10**12), (17, 10**12 - 1), (4, 10**12 - 2)):
        params = workload.generate(seed, n)
        assert params["n"] == n
        got = workload.specialist(params)
        assert type(got) is int and got == by_differences(params)


if __name__ == "__main__":
    check()
