"""Check the literal expression and two independent ways to sum the fixtures."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and len(SOURCE.splitlines()) == 1
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    direct_node, = [node for node in functions if node.name == "direct"]
    result = direct_node.body[-1]
    assert isinstance(result, ast.Return)
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    assert ast.dump(result.value) == ast.dump(expression.value)


def inputs(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "header_bytes", "event_bytes"}
    assert all(type(value) is int for value in params.values())
    assert params["n"] == n
    assert 1 <= params["header_bytes"] <= 1_000_000
    assert 1 <= params["event_bytes"] <= 1_000_000
    return params


def extrapolate(params):
    # A linear cost summed over each affine range gains at most one degree
    # per loop. Five samples determine the polynomial of degree at most four.
    values = [direct(dict(params, n=size)) for size in range(7)]
    total = 0
    for order in range(5):
        total += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return total


def main():
    check_source()
    for seed in range(20):
        for n in range(13):
            params = inputs(seed, n)
            before = params.copy()
            expected = direct(params)
            actual = specialist(params)
            assert type(expected) is int and type(actual) is int
            assert expected == actual, (params, expected, actual)
            assert params == before
    # Two rows require three key presses. The files hold one, two and three
    # events respectively, each with its own header.
    example = {"n": 2, "header_bytes": 16, "event_bytes": 4}
    assert direct(example) == 3 * 16 + 6 * 4 == specialist(example)
    for seed in (23, 51, 79):
        params = inputs(seed, 10**12)
        expected = extrapolate(params)
        result = specialist(params)
        assert type(result) is int and result == expected, (params, expected, result)
    print("Source matches. Passed 260 small cases, one hand check and three large checks.")


if __name__ == "__main__":
    main()
