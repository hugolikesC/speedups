"""Check the recorded comprehension, the literal loop and a reflection identity."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    program = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in program.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node for node in function.body if isinstance(node, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert ast.dump(returned.value) == ast.dump(statement.value)


def reflected_mass(params):
    # The stack at (i,j) has i+j+1 tiles. Its insert count splits into
    # C(i+1,2) + C(j+1,2) + i*j. Sum over the square and the diagonal.
    n, tile, ballast = params["n"], params["tile"], params["ballast"]
    pairs = comb(n, 2)
    square = tile * n**3 + ballast * (2*n*comb(n+1, 3) + pairs**2)
    diagonal = tile * n**2 + ballast * (4*comb(n, 3) + 3*pairs)
    twice = square + diagonal
    assert twice % 2 == 0
    return twice // 2


def main():
    check_source()
    short = large = 0
    for seed in range(24):
        for n in range(11):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == {"n", "tile", "ballast"}
            assert all(type(v) is int for v in params.values())
            assert params["n"] == n and params == generate(seed, n)
            assert 48 <= params["tile"] <= 111 and 1 <= params["ballast"] <= 4
            before = params.copy()
            actual, reference = direct(params), specialist(params)
            assert type(actual) is int and type(reference) is int
            assert actual == reference == reflected_mass(params), (seed, n)
            assert params == before
            short += 1
        for n in (10**11 + 37, 10**12 - 1, 10**12):
            params = generate(seed, n)
            result = specialist(params)
            assert type(result) is int and result == reflected_mass(params), (seed, n)
            large += 1
    print("Source matched and passed", short, "small and", large, "large comparisons.")


if __name__ == "__main__":
    main()
