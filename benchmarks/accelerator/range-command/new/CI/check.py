"""Check literal loop identity and independent small and large totals."""

import ast
import builtins
from inspect import getsource
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    code = ast.parse(SOURCE)
    assert len(code.body) == 1 and isinstance(code.body[0], ast.Expr)
    call = code.body[0].value
    function = ast.parse(getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(function.body[-1].value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    assert len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    stops = ("n", "holders + 1", "holders + guests")
    indices = ("holders", "guests", "place")
    names = {"n", "front", "spacing"}
    for clause, name, stop in zip(gen.generators, indices, stops):
        assert not clause.is_async and not clause.ifs
        assert clause.target.id == name and name not in names
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        assert len(clause.iter.args) == 1
        assert ast.dump(clause.iter.args[0]) == ast.dump(ast.parse(stop).body[0].value)
        names.add(name)
    assert names.isdisjoint(vars(builtins))
    assert {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)} == names | {"range"}
    assert len(list(ast.walk(gen.elt))) <= 50
    assert ast.dump(gen.elt) == ast.dump(ast.parse("front + place * spacing").body[0].value)


def independent(params):
    # Summing a linear distance over three linear upper bounds raises
    # the polynomial degree by at most three. Recover Newton coefficients
    # from five tiny literal totals without using the specialist formula.
    values = [direct(dict(params, n=n)) for n in range(5)]
    answer = 0
    for order in range(5):
        answer += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    return answer


def check():
    syntax()
    for seed in range(-5, 15):
        for n in range(13):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == {"n", "front", "spacing"}
            assert all(type(v) is int for v in params.values())
            assert params["n"] == n and params == generate(seed, n)
            assert 600 <= params["front"] <= 1800 and 450 <= params["spacing"] <= 1100
            initial = params.copy()
            expected = direct(params)
            assert params == initial and type(expected) is int
            actual = specialist(params)
            assert params == initial and type(actual) is int
            assert expected == actual, (params, actual, expected)
            if n <= 1:
                assert actual == 0
            if n == 2:
                assert actual == 3 * params["front"] + params["spacing"]
    for seed, n in ((11, 10**12), (31, 10**12 - 1)):
        params = generate(seed, n)
        total = specialist(params)
        assert type(total) is int and total > 2**64
        assert total == independent(params)


if __name__ == "__main__":
    check()
