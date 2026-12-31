"""Check the literal query, the geometric interpretation and large totals."""

import ast
from itertools import product
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement, = (node for node in function.body if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(statement.value) == ast.dump(expression)
    query, = expression.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 3
    assert sum(1 for _ in ast.walk(query.elt)) <= 50
    names = {node.id for node in ast.walk(query) if isinstance(node, ast.Name)}
    indices = {clause.target.id for clause in query.generators}
    return names - indices - {"range"}


def by_dimensions(p):
    # Choose width, height and thickness increments independently, then
    # discard combinations that exceed the adjustment budget.
    total = 0
    for x, y, z in product(range(p["n"]), repeat=3):
        if x + y + z < p["n"]:
            area = (p["width"] + p["pitch"] * x) * (p["height"] + p["pitch"] * y)
            total += area * (p["film"] + p["rise"] * z)
    return total


def extrapolate(p):
    # The integrand is cubic. Each of three affine sums raises its degree
    # by at most one. Interpolate on 0..6 using integer Lagrange weights.
    n = p["n"]
    assert n > 6
    total = 0
    for k in range(7):
        weight = (-1)**(6 - k) * comb(n, k) * comb(n - k - 1, 6 - k)
        total += weight * by_dimensions(dict(p, n=k))
    return total


def check():
    required = check_source()
    for index in range(24):
        seed = 107 * index
        for n in range(10):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert type(params) is dict and set(params) == required
            assert params["n"] == n
            for key, value in params.items():
                assert type(value) is int and 0 <= value <= 10**12
                if key != "n":
                    assert value <= 1000000
            expected = by_dimensions(params)
            literal = direct(params)
            fast = specialist(params)
            assert type(literal) is type(fast) is int
            assert literal == fast == expected, (seed, n)
            if n > 6:
                assert extrapolate(params) == expected
    for seed in (0, 317, 1199):
        for n in (10**12 - 1, 10**12):
            params = generate(seed, n)
            result = specialist(params)
            assert type(result) is int and result == extrapolate(params), (seed, n)


if __name__ == "__main__":
    check()
