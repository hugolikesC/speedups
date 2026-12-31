"""Check the literal sum, small archives and a large extrapolation."""

import ast
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert SOURCE.isascii() and len(SOURCE) <= 800 and len(SOURCE.splitlines()) == 1
    assert ast.dump(result.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def extrapolate(params):
    # An affine summand and four sums with linear limits give degree at
    # most five in n. Evaluate Newton's series using six literal sums.
    values = [direct(dict(params, n=i)) for i in range(6)]
    total = 0
    for order in range(6):
        total += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return total


def main():
    check_source()
    for seed in range(-12, 12):
        for n in range(9):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert params.keys() == {"n", "header", "entry"} and params["n"] == n
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in params.values())
            answer = specialist(params)
            assert type(answer) is int and answer == direct(params), params

    for n in (10**12 - 1, 10**12):
        for header, entry in ((1, 0), (0, 1), (24, 36), (96, 8)):
            params = {"n": n, "header": header, "entry": entry}
            assert specialist(params) == extrapolate(params), params


if __name__ == "__main__":
    main()
