"""Check the literal comprehension and the two-aisle trip calculation."""

import ast
from math import comb
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def check_syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    source_tree = ast.parse(SOURCE)
    assert len(source_tree.body) == 1
    expression = source_tree.body[0].value
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(expression) == ast.dump(result.value)

    assert expression.func.id == "sum" and not expression.keywords
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 2
    for clause, name, stop in zip(generator.generators, ("far", "near"), ("n", "far")):
        assert not clause.ifs and not clause.is_async and clause.target.id == name
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        assert len(clause.iter.args) == 1 and clause.iter.args[0].id == stop

    def shape(node):
        if isinstance(node, ast.Name):
            return 1, 1, int(node.id in ("far", "near"))
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            return 1, 1, 0
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        nx, hx, dx = shape(node.left)
        ny, hy, dy = shape(node.right)
        degree = dx + dy if isinstance(node.op, ast.Mult) else max(dx, dy)
        return nx + ny + 1, 1 + max(hx, hy), degree

    nodes, depth, degree = shape(generator.elt)
    assert nodes <= 50 and depth <= 16 and degree == 1
    names = {node.id for node in ast.walk(expression) if isinstance(node, ast.Name)}
    return names - {"sum", "range", "near", "far"}


def checked_params(seed, size, names):
    params = generate(seed, size)
    assert type(params) is dict and params == generate(seed, size)
    assert set(params) == names and params["n"] == size
    for key, value in params.items():
        assert type(value) is int
        if key != "n":
            assert 1 <= value <= 1000000
    assert params["empty"] < params["single"] < params["full"]
    return params


def count_crossings(params):
    # Every trip uses the lead segment twice. For each remaining segment
    # count trips with both stops beyond it and trips with one on each side.
    n = params["n"]
    pairs = comb(n, 2)
    cost = pairs * (params["lead"] * (params["empty"] + params["full"])
                    + 2 * params["handoff"])
    for before in range(1, n):
        after = n - before
        outbound_empty = comb(after, 2)
        outbound_single = before * after
        returning = pairs - comb(before, 2)
        cost += params["pitch"] * (
            outbound_empty * params["empty"]
            + outbound_single * params["single"]
            + returning * params["full"]
        )
    return cost


def check_large(params):
    # Each trip cost is affine in two triangular indices, so the total
    # is at most cubic in n when all rates and distances stay fixed.
    values = [direct(dict(params, n=i)) for i in range(7)]
    differences = values[:4]
    first = []
    while differences:
        first.append(differences[0])
        differences = [y - x for x, y in zip(differences, differences[1:])]

    def extrapolate(n):
        return sum(comb(n, degree) * coeff for degree, coeff in enumerate(first))

    for i in (4, 5, 6):
        assert values[i] == extrapolate(i)
    expected = extrapolate(params["n"])
    actual = specialist(params)
    assert type(actual) is int and actual == expected and actual > 2**63


def main():
    names = check_syntax()
    rng = Random(7831)
    for size in range(18):
        for _ in range(16):
            seed = rng.getrandbits(32)
            params = checked_params(seed, size, names)
            original = params.copy()
            literal = direct(params)
            answer = specialist(params)
            assert type(literal) is int and type(answer) is int
            assert params == original
            assert literal == answer == count_crossings(params), (size, seed)
    for seed, size in ((3, 10**12), (41, 10**12 - 1), (811, 10**11 + 17)):
        check_large(checked_params(seed, size, names))
    print("Verified syntax, 288 small inputs and three large inputs")


if __name__ == "__main__":
    main()
