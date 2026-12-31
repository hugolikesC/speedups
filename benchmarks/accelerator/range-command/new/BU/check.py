"""Verify the source, short routes and independent polynomial extrapolation."""

import ast
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_source():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 800 and len(source.splitlines()) == 1
    expected, = ast.parse(source).body
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned = direct.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(returned.value) == ast.dump(expected.value)
    generator, = expected.value.args
    assert len(generator.generators) == 4
    assert len(list(ast.walk(generator.elt))) <= 50
    names = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    indices = {clause.target.id for clause in generator.generators}
    assert len(indices) == 4
    assert names - indices - {"range"} == set(workload.generate(0, 0))


def by_unloading(params):
    # Give the central pot coordinate zero and empty the cart one dose at a time.
    mass_steps = 0
    for radius in range(params["n"]):
        for start in range(-radius, 1):
            for end in range(radius + 1):
                water = (end - start + 1) * params["dose_g"]
                position = start - 1
                while position < end:
                    mass_steps += params["cart_g"] + water
                    position += 1
                    water -= params["dose_g"]
                assert water == 0
    return mass_steps * params["pitch_cm"]


def from_differences(params):
    # Four affine sums of a linear expression give degree at most five.
    # Direct values at 0 through 5 determine its Newton coefficients.
    layer = [workload.direct(dict(params, n=k)) for k in range(8)]
    answer = 0
    for degree in range(6):
        answer += comb(params["n"], degree) * layer[0]
        layer = [b - a for a, b in zip(layer, layer[1:])]
    assert layer == [0, 0]
    return answer


def check():
    check_source()
    count = 0
    for seed in range(-12, 20):
        for n in range(8):
            params = workload.generate(seed, n)
            assert type(params) is dict and params == workload.generate(seed, n)
            assert params["n"] == n and all(type(v) is int for v in params.values())
            assert all(0 < v <= 1000000 for k, v in params.items() if k != "n")
            expected = by_unloading(params)
            direct = workload.direct(params)
            analytic = workload.specialist(params)
            assert type(direct) is type(analytic) is int
            assert direct == expected == analytic, (seed, n, expected, direct, analytic)
            count += 1

    for seed, n in ((0, 10**12), (-1, 10**12), (437, 10**12 - 1)):
        params = workload.generate(seed, n)
        assert params["n"] == n
        expected = from_differences(params)
        actual = workload.specialist(params)
        assert type(actual) is int and expected == actual, (seed, n, expected, actual)
    print(count, "small cases and three large polynomial checks passed")


if __name__ == "__main__":
    check()
