"""Check source identity, window boundaries and exact polynomial sums."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and "\n" not in SOURCE
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    fn, = (node for node in tree.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    literal = fn.body[-1]
    assert isinstance(literal, ast.Return)
    parsed, = ast.parse(SOURCE).body
    assert ast.dump(literal.value) == ast.dump(parsed.value)
    generator, = literal.value.args
    assert len(generator.generators) == 3
    assert len(list(ast.walk(generator.elt))) <= 50


def by_overlap(params):
    # Place each candidate by its start and test intersection explicitly.
    n = params["n"]
    total = 0
    for length in range(1, n + 1):
        for duration in range(1, length + 1):
            for start in range(-n, n + 1):
                if max(start, 0) < min(start + duration, length):
                    total += params["lag_cost"] * start**2
                    total += params["trim_cost"] * (length - duration)
    return total


def by_differences(params):
    # Three affine range sums raise total degree at most from two to five.
    # Six values therefore determine the exact polynomial at every n.
    row = [direct({**params, "n": k}) for k in range(6)]
    result = 0
    for order in range(6):
        result += comb(params["n"], order) * row[0]
        row = [b - a for a, b in zip(row, row[1:])]
    return result


def main():
    check_source()
    for n in range(9):
        for seed in range(-13, 14):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert set(params) == {"n", "lag_cost", "trim_cost"}
            assert all(type(v) is int for v in params.values())
            assert params["n"] == n
            assert 1 <= params["lag_cost"] <= 9 and 1 <= params["trim_cost"] <= 30
            reference = direct(params)
            actual = specialist(params)
            assert type(actual) is int and type(reference) is int
            assert actual == reference == by_overlap(params), (params, actual, reference)

    for n in (10**12 - 2, 10**12 - 1, 10**12):
        for params in (generate(91, n), {"n": n, "lag_cost": 1, "trim_cost": 0},
                       {"n": n, "lag_cost": 0, "trim_cost": 1}):
            got = specialist(params)
            assert type(got) is int and got == by_differences(params), (params, got)
    print("Source matches, 243 small cases and 9 large checks passed")


if __name__ == "__main__":
    main()
