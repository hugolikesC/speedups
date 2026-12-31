"""Check the literal expression, small rosters and exact polynomial interpolation."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_expression():
    assert SOURCE.isascii() and "\n" not in SOURCE and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned = function.body[-1]
    assert isinstance(returned, ast.Return)
    expr, = ast.parse(SOURCE).body
    assert isinstance(expr, ast.Expr)
    assert ast.dump(returned.value) == ast.dump(expr.value)
    generator, = expr.value.args
    assert len(generator.generators) == 3
    assert len(list(ast.walk(generator.elt))) <= 50


def interpolated(params):
    # The summand has degree two. Each of three sums with affine bounds
    # increases the degree by at most one. Six samples suffice.
    values = [direct(dict(params, n=k)) for k in range(6)]
    answer = 0
    for order in range(6):
        answer += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    return answer


def main():
    check_expression()
    small = 0
    for seed in range(24):
        for n in range(9):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert type(params) is dict and set(params) == {"n", "cover", "weight"}
            assert params["n"] == n and all(type(x) is int for x in params.values())
            assert 2 <= params["cover"] <= 30 and 1 <= params["weight"] <= 8
            expected = direct(params)
            result = specialist(params)
            assert type(result) is type(expected) is int
            assert result == expected, (params, result, expected)
            small += 1
    # Six possible placements, three exactly one day from handover.
    assert direct({"n": 2, "cover": 11, "weight": 7}) == 6 * 11 + 3 * 7
    for n in (10**12 - 1, 10**12):
        for cover, weight in ((2, 8), (30, 1), (17, 5)):
            params = {"n": n, "cover": cover, "weight": weight}
            assert specialist(params) == interpolated(params), params
    print("Verified source identity,", small, "small inputs and six large inputs.")


if __name__ == "__main__":
    main()
