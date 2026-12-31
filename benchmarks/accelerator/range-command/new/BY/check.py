"""Check the literal program, its analytic counts and a separate extrapolation."""

import ast
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


RATES = ("reset", "scan", "review", "wrap")
LIMIT = 10**12


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (node for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned = literal.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(statement.value) == ast.dump(returned.value)
    generator, = statement.value.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 4
    indices = {clause.target.id for clause in generator.generators}
    referenced = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    assert referenced - indices - {"range"} == {"n", *RATES}


def checked_input(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", *RATES} and params["n"] == n
    assert all(type(x) is int for x in params.values())
    assert 0 <= params["n"] <= LIMIT
    assert all(abs(params[key]) <= 1_000_000 for key in RATES)
    return params


def extrapolate(params):
    # Four affine range sums raise the degree of a linear summand to at
    # most five. Six samples suffice in the binomial basis.
    values = [direct({**params, "n": m}) for m in range(6)]
    result = 0
    for order in range(6):
        result += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    return result


def main():
    check_source()
    count = 0
    for seed in range(24):
        for n in range(9):
            params = checked_input(seed, n)
            literal = direct(params)
            exact = specialist(params)
            assert type(literal) is type(exact) is int
            assert literal == exact, (params, literal, exact)
            count += 1

    # One empty rehearsal and fifteen runs with one plus two parcels.
    for rate, expected in zip(RATES, (16, 45, 28, 14)):
        units = {key: int(key == rate) for key in RATES}
        params = {"n": 2, **units}
        assert direct(params) == specialist(params) == expected
        params["n"] = LIMIT
        assert specialist(params) == extrapolate(params)

    for n in (LIMIT - 1, LIMIT):
        for seed in (3, 47, 521):
            params = checked_input(seed, n)
            answer = specialist(params)
            assert type(answer) is int and answer == extrapolate(params)
    print(count, "small comparisons, four unit counts and ten large projections passed")


if __name__ == "__main__":
    main()
