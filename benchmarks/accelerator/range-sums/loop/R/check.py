"""Validate the literal loop and the closed form on small and large trays."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    stmt, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (node for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in literal.body if isinstance(node, ast.Return))
    assert ast.dump(stmt.value) == ast.dump(result.value)
    call = stmt.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    expected = ("n", "tray + 1", "stack + 1", "target + 1")
    for clause, stop in zip(gen.generators, expected):
        assert not clause.ifs and not clause.is_async
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        arg, = clause.iter.args
        assert ast.dump(arg) == ast.dump(ast.parse(stop).body[0].value)
    loops = {clause.target.id for clause in gen.generators}
    assert loops == {"tray", "stack", "target", "depth"}
    refs = {node.id for node in ast.walk(call) if isinstance(node, ast.Name)}
    assert refs - loops - {"sum", "range"} == set(generate(0, 0))


def large_check(seed, n):
    # The summand is linear in the loop indices. Four sums to affine
    # bounds give degree at most five in n. Reconstruct it from small displays.
    params = generate(seed, n)
    samples = [direct(dict(params, n=k)) for k in range(7)]
    expected = 0
    for order in range(6):
        expected += samples[0] * comb(n, order)
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    actual = specialist(params)
    assert type(actual) is int and actual == expected


def main():
    check_source()
    for seed in range(-10, 18):
        for n in range(9):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert set(params) == {"n", "reach", "spacing", "thickness"}
            assert all(type(value) is int for value in params.values())
            assert params["n"] == n
            assert all(0 < value <= 1000000 for key, value in params.items() if key != "n")
            snapshot = params.copy()
            observed = direct(params)
            assert params == snapshot and type(observed) is int
            calculated = specialist(params)
            assert params == snapshot and type(calculated) is int
            assert observed == calculated, (seed, n, observed, calculated)
            if n == 2:
                # Five return trips, three to stack 1 and one below its top.
                assert observed == (10 * params["reach"] + 6 * params["spacing"]
                                    + 2 * params["thickness"])
    large_check(83, 10**12)
    large_check(1201, 10**12 - 1)
    print("Verified source, 252 small cases and two large extrapolations")


if __name__ == "__main__":
    main()
