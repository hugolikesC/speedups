"""Check literal syntax, direct small catalogues and independent interpolation."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert len(SOURCE.splitlines()) == 1 and "\n" not in SOURCE
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    fn = next(node for node in module.body if isinstance(node, ast.FunctionDef)
              and node.name == "direct")
    result = fn.body[-1]
    assert isinstance(result, ast.Return)
    expr = ast.parse(SOURCE).body[0].value
    assert ast.dump(expr) == ast.dump(result.value)
    assert expr.func.id == "sum" and len(expr.args) == 1
    query = expr.args[0]
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4
    assert len(list(ast.walk(query.elt))) <= 50
    for clause in query.generators:
        assert clause.iter.func.id == "range" and len(clause.iter.args) == 1
        assert not clause.ifs and not clause.is_async
    indices = {clause.target.id for clause in query.generators}
    assert len(indices) == 4
    parameters = {node.id for node in ast.walk(expr) if isinstance(node, ast.Name)}
    assert parameters - indices - {"range", "sum"} == set(generate(0, 0))


def small_catalogues():
    tests = 0
    for seed in range(-16, 16):
        for n in range(8):
            params = generate(seed, n)
            assert type(params) is dict and generate(seed, n) == params
            assert set(params) == {"n", "density", "facing"} and params["n"] == n
            assert all(type(x) is int for x in params.values())
            assert 1 <= params["density"] <= 1_000_000
            assert 1 <= params["facing"] <= 1_000_000
            expected = direct(params)
            got = specialist(params)
            assert type(got) is type(expected) is int and got == expected, (params, got, expected)
            if n == 0:
                assert got == 0
            if n == 1:
                assert got == 2 * params["density"] + 3 * params["facing"]
            tests += 1
    return tests


def interpolate(params):
    # Four affine upper bounds increase total polynomial degree by at most
    # four. The cubic integrand therefore needs just eight literal samples.
    values = [direct(dict(params, n=k)) for k in range(8)]
    total = 0
    for order in range(8):
        total += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return total


def large_catalogues():
    for n in (10**12 - 1, 10**12):
        # Isolate each physical unit as well as testing an ordinary combination.
        for params in (generate(-77, n), {"n": n, "density": 1, "facing": 0},
                       {"n": n, "density": 0, "facing": 1}):
            actual = specialist(params)
            assert type(actual) is int and actual == interpolate(params), params


if __name__ == "__main__":
    check_syntax()
    checked = small_catalogues()
    large_catalogues()
    print(f"Matched {checked} small catalogues and six independent large checks.")
