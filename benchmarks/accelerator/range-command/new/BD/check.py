"""Check literal syntax, small atlases and a separate polynomial extrapolation."""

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
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement = function.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(statement.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def extrapolate(params):
    # Summing a linear expression over three affine ranges gives degree
    # at most four. Five small literal results determine the whole polynomial.
    values = [direct(dict(params, n=i)) for i in range(5)]
    total = 0
    for order in range(5):
        total += values[0] * comb(params["n"], order)
        values = [right - left for left, right in zip(values, values[1:])]
    return total


def check():
    check_source()
    cases = 0
    for seed in range(-10, 10):
        for n in range(12):
            params = generate(seed, n)
            assert type(params) is dict and set(params) == {"n", "edge", "ramp"}
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(v) is int for v in params.values())
            assert 1 <= params["edge"] <= 32 and 1 <= params["ramp"] <= 8
            expected = direct(params)
            actual = specialist(params)
            assert type(actual) is type(expected) is int and actual == expected, params
            cases += 1

    # Check each contribution separately and then the generated mixtures.
    for n in (10**12 - 1, 10**12):
        inputs = [generate(seed, n) for seed in (4, 29, 76)]
        inputs.extend(({"n": n, "edge": 1, "ramp": 0},
                       {"n": n, "edge": 0, "ramp": 1}))
        for params in inputs:
            answer = specialist(params)
            assert type(answer) is int and answer == extrapolate(params), params
    print(f"Matching source, {cases} small cases and 10 independent large checks")


if __name__ == "__main__":
    check()
