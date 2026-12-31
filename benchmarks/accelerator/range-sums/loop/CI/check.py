"""Check the literal loop, small placements and an independent large extrapolation."""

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
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(expression) == ast.dump(function.body[-1].value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    assert len(expression.args) == 1 and not expression.keywords
    gen = expression.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    names = {"n", "drag", "stiffness"}
    stop = "n"
    for loop in gen.generators:
        assert not loop.ifs and not loop.is_async
        assert loop.target.id not in names and not loop.target.id.startswith("_")
        assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
        assert not loop.iter.keywords and len(loop.iter.args) == 1
        assert loop.iter.args[0].id == stop
        stop = loop.target.id
        names.add(stop)
    assert names.isdisjoint(vars(builtins))
    assert {node.id for node in ast.walk(gen.elt) if isinstance(node, ast.Name)} == names - {"n"}
    assert len(list(ast.walk(gen.elt))) <= 50
    assert degree(gen.elt) + len(gen.generators) <= 9


def degree(node, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and node.value == 2
        return 0
    if isinstance(node, ast.Name):
        return int(node.id not in ("drag", "stiffness"))
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = degree(node.left, depth + 1)
    right = degree(node.right, depth + 1)
    return left + right if isinstance(node.op, ast.Mult) else max(left, right)


def extrapolate(params):
    # Each summation with a variable upper limit raises total polynomial
    # degree by at most one. Seven direct values determine degree at most six.
    column = [direct(dict(params, n=i)) for i in range(7)]
    result = 0
    for order in range(7):
        result += comb(params["n"], order) * column[0]
        column = [b - a for a, b in zip(column, column[1:])]
    return result


def check():
    syntax()
    for seed in range(20):
        for n in range(13):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == {"n", "drag", "stiffness"}
            assert all(type(v) is int for v in params.values())
            assert params == generate(seed, n) and params["n"] == n
            assert 30 <= params["drag"] <= 750 and 2 <= params["stiffness"] <= 75
            original = params.copy()
            result = direct(params)
            assert type(result) is int and params == original
            analytic = specialist(params)
            assert type(analytic) is int and analytic == result and params == original
            if n < 4:
                assert result == 0
            if n == 4:
                assert result == 6 * params["drag"] + params["stiffness"]
    for seed, n in ((13, 10**12), (23, 10**12 - 1)):
        params = generate(seed, n)
        large = specialist(params)
        assert type(large) is int and large == extrapolate(params) and large > 2**64


if __name__ == "__main__":
    check()
