"""Independent structure, volume and large-input checks."""

import ast
import inspect
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    literal = ast.parse(SOURCE).body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(result.value) == ast.dump(literal)
    loops = literal.args[0].generators
    assert len(loops) == 4
    assert [item.target.id for item in loops] == ["bay", "layer", "row", "block"]
    assert ast.dump(loops[0].iter) == ast.dump(ast.parse("range(n)").body[0].value)
    assert ast.dump(loops[-1].iter) == ast.dump(ast.parse("range(bay + row + 1)").body[0].value)
    names = {item.id for item in ast.walk(literal) if isinstance(item, ast.Name)}
    assert names - {"sum", "range", "bay", "layer", "row", "block"} == set(generate(0, 0))


def check_large(params):
    # Four summations of a linear polynomial give degree at most five.
    # Determine its Newton coefficients using the literal loop at 0 through 5.
    values = [direct(dict(params, n=k)) for k in range(8)]
    expected = 0
    for order in range(6):
        expected += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    assert specialist(params) == expected


def main():
    check_source()
    seen = set()
    for seed in range(32):
        for n in range(8):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            original = params.copy()
            assert params["n"] == n
            assert all(type(v) is int and 0 <= v <= 10**6 for v in params.values())
            seen.add(params["rise"])
            actual, expected = specialist(params), direct(params)
            assert type(actual) is type(expected) is int
            assert actual == expected and params == original
    assert seen == {0, 1, 2, 3}

    # Two bays contain three top blocks and five thicker blocks.
    example = dict(n=2, width=80, depth=40, thickness=15, rise=2)
    assert direct(example) == specialist(example) == 416000
    for seed in (0, 1, 2, 3):
        check_large(generate(seed, 10**12))
    print("Source matches. 256 small cases, one hand count and four large checks passed.")


if __name__ == "__main__":
    main()
