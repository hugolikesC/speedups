"""Verify the literal query and extrapolate its integer finite differences."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def degree(node, indices):
    if isinstance(node, ast.Constant):
        return 0
    if isinstance(node, ast.Name):
        return int(node.id in indices)
    assert isinstance(node, ast.BinOp)
    left, right = degree(node.left, indices), degree(node.right, indices)
    if isinstance(node.op, ast.Mult):
        return left + right
    assert isinstance(node.op, (ast.Add, ast.Sub))
    return max(left, right)


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and "\n" not in SOURCE
    statement, = ast.parse(SOURCE).body
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    query, = statement.value.args
    indices = {loop.target.id for loop in query.generators}
    assert len(indices) == len(query.generators) == 4
    assert len(list(ast.walk(query.elt))) <= 50
    assert degree(query.elt, indices) == 2
    return {item.id for item in ast.walk(query) if isinstance(item, ast.Name)} - indices - {"range"}


def by_differences(params):
    # Each affine range sum raises total degree by at most one. The
    # quadratic summand therefore needs only differences zero through six.
    values = [direct(dict(params, n=size)) for size in range(8)]
    result = 0
    for order in range(7):
        result += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return result


def check():
    keys = check_source()
    count = 0
    for seed in range(-15, 15):
        for n in range(7):
            params = generate(seed, n)
            assert type(params) is dict and set(params) == keys
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
            actual, expected = specialist(params), direct(params)
            assert type(actual) is type(expected) is int and actual == expected, params
            if n == 1:
                mass = params["main_g"] + params["trim_g"] + 2 * params["pin_g"]
                assert expected == mass * params["pitch_mm"]
            count += 1
    for seed in (3, 19, 127):
        params = generate(seed, 10**12)
        assert params["n"] == 10**12
        assert specialist(params) == by_differences(params)
    print("Passed source identity,", count, "small comparisons and three large projections")


if __name__ == "__main__":
    check()
