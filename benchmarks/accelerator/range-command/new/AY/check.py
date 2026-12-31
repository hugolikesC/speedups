"""Check the source, small literal sums and independent polynomial identities."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    literal, = (node.value for node in function.body if isinstance(node, ast.Return))
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(literal) == ast.dump(expression)
    generator, = expression.args
    assert len(generator.generators) == 4
    assert all(not loop.ifs and not loop.is_async for loop in generator.generators)


def newton(params):
    # A degree-one summand and four sums with affine bounds give degree
    # at most five in n. Six literal values determine every coefficient.
    values = [direct(dict(params, n=k)) for k in range(6)]
    result = 0
    for order in range(6):
        result += comb(params["n"], order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return result


def check_params(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "base", "trend", "fatigue"} and params["n"] == n
    assert all(type(value) is int for value in params.values())
    assert all(abs(params[key]) <= 1_000_000 for key in ("base", "trend", "fatigue"))
    return params


def main():
    check_source()
    for seed in range(-12, 12):
        for n in range(9):
            params = check_params(seed, n)
            got = specialist(params)
            assert type(got) is int and got == direct(params), params
    large = [check_params(seed, 10**12) for seed in (-7, 0, 19)]
    for weights in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (-1000000, 1000000, 1000000)):
        large.append(dict(zip(("n", "base", "trend", "fatigue"), (10**12, *weights))))
    for params in large:
        got = specialist(params)
        assert type(got) is int and got == newton(params), params
    print("Verified source identity, 216 literal cases and seven large polynomial checks")


if __name__ == "__main__":
    main()
