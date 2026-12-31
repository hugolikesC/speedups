"""Verify the static loops, a small layout and the large analytic result."""

import ast
import inspect
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    expression = ast.parse(SOURCE, mode="eval").body
    returned = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression) == ast.dump(returned.value)
    gen = expression.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    assert len(list(ast.walk(gen.elt))) <= 50
    assert all(not g.ifs and not g.is_async for g in gen.generators)
    assert ast.dump(gen.generators[-1].iter) == ast.dump(
        ast.parse("range(left + right + 2)", mode="eval").body)
    fields = {part.id for part in ast.walk(expression) if isinstance(part, ast.Name)}
    return fields - {g.target.id for g in gen.generators} - {"sum", "range"}


def from_differences(params):
    # Summing a quadratic over three affine ranges produces degree at
    # most five in n. The first six literal sums determine this polynomial.
    samples = [direct(dict(params, n=i)) for i in range(8)]
    total = 0
    for order in range(6):
        total += comb(params["n"], order) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0, 0]
    return total


def main():
    fields = syntax()
    # For lengths (1,1), (2,1) and (2,2), the marks are respectively
    # (-7,3), (-17,-7,3) and (-17,-7,3,13) millimetres from the join.
    example = dict(n=2, pitch=10, inset=3)
    assert direct(example) == specialist(example) == 58 + 347 + 516
    for seed in range(-12, 12):
        for n in range(12):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == fields
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(v) is int for v in params.values())
            assert 0 < params["inset"] < params["pitch"] <= 1_000_000
            value = specialist(params)
            assert type(value) is int and value == direct(params), params
    for n in (10**12 - 1, 10**12):
        for seed in range(8):
            params = generate(seed, n)
            value = specialist(params)
            assert type(value) is int and value == from_differences(params)
    print("Matched both syntax trees, the worked example, 288 small and 16 large cases.")


if __name__ == "__main__":
    main()
