"""Compare the literal grid, closed form and finite differences."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert len(SOURCE.splitlines()) == 1
    expression, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned = function.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression.value) == ast.dump(returned.value)
    generator, = expression.value.args
    assert len(generator.generators) == 4
    assert sum(1 for _ in ast.walk(generator.elt)) <= 50
    indices = {clause.target.id for clause in generator.generators}
    assert len(indices) == 4
    identifiers = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    params = generate(0, 1)
    assert set(params) == identifiers - indices - {"range"}
    assert not indices.intersection(params)


def check_small():
    count = 0
    for seed in range(25):
        for n in range(8):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert params["n"] == n
            assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
            original = params.copy()
            actual = specialist(params)
            assert params == original and type(actual) is int
            expected = direct(params)
            assert params == original and type(expected) is int
            assert actual == expected, (params, actual, expected)
            if n == 1:
                # Two one-panel spans and one two-panel span.
                assert actual == (3 * (params["mount_cents"] + params["tile_cents"])
                                  + 4 * params["panel_cents"])
            count += 1
    assert count >= 180
    return count


def check_large(params):
    # The summand has degree two. Summation to an affine stop increases
    # total degree by at most one, so degree six suffices after four sums.
    # Keep all rates fixed while obtaining differences from small grids.
    values = [direct(dict(params, n=i)) for i in range(8)]
    expected = 0
    for order in range(7):
        expected += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    actual = specialist(params)
    assert type(actual) is int and actual == expected, (params, actual, expected)


def main():
    check_source()
    count = check_small()
    limit = 10**12
    check_large(generate(735, limit))
    # Isolate the three contributions to prevent compensating errors.
    for rate in ("mount_cents", "tile_cents", "panel_cents"):
        params = dict(n=limit, mount_cents=0, tile_cents=0, panel_cents=0)
        params[rate] = 1
        check_large(params)
    print(count, "small grids and four large integer checks passed")


if __name__ == "__main__":
    main()
