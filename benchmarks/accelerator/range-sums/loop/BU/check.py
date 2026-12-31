"""Check literal quotes, a count by group size and large polynomial values."""

import ast
import builtins
from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def formula_shape(node, indices):
    if isinstance(node, ast.Name):
        return int(node.id in indices), 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int
        return 0, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Add, ast.Sub))
    a, left = formula_shape(node.left, indices)
    b, right = formula_shape(node.right, indices)
    degree = a + b if isinstance(node.op, ast.Mult) else max(a, b)
    return degree, 1 + max(left, right)


def check_syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    program = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in program.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement = function.body[-1]
    assert isinstance(statement, ast.Return)
    source, = ast.parse(SOURCE).body
    assert isinstance(source, ast.Expr)
    call = source.value
    assert ast.dump(call) == ast.dump(statement.value)
    assert type(call) is ast.Call and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 4
    names = [clause.target.id for clause in gen.generators]
    assert len(set(names)) == 4
    for clause, stop in zip(gen.generators, ("n", "row + 2", "last", "divider + 1")):
        assert not clause.ifs and not clause.is_async
        assert type(clause.iter) is ast.Call and clause.iter.func.id == "range"
        assert len(clause.iter.args) == 1 and not clause.iter.keywords
        assert ast.dump(clause.iter.args[0]) == ast.dump(ast.parse(stop).body[0].value)
    parameters = set(generate(0, 0))
    assert not parameters.intersection(names)
    for name in parameters.union(names):
        assert name.isidentifier() and name[0].isalpha() and name.isascii()
        assert not iskeyword(name) and not hasattr(builtins, name)
    used = {node.id for node in ast.walk(call) if type(node) is ast.Name}
    assert used == parameters.union(names, {"sum", "range"})
    degree, depth = formula_shape(gen.elt, names)
    assert degree == 1 and depth <= 16 and len(list(ast.walk(gen.elt))) <= 50


def by_group_size(params):
    # For a particular pair of group sizes, each possible starting seat
    # contributes one quote. This calculation uses no boundary indices.
    total = 0
    for width in range(2, params["n"] + 2):
        for adults in range(1, width):
            for juniors in range(1, width - adults + 1):
                placements = width - adults - juniors + 1
                cost = (params["bundle"] + params["adult"] * (adults - 1)
                        + params["junior"] * (juniors - 1))
                total += placements * cost
    return total


def extrapolate(params):
    # A linear price and four affine sums give degree at most five in n.
    samples = [direct(dict(params, n=size)) for size in range(6)]
    differences = []
    while samples:
        differences.append(samples[0])
        samples = [b - a for a, b in zip(samples, samples[1:])]

    def predict(size):
        return sum(comb(size, k) * d for k, d in enumerate(differences))

    assert predict(11) == direct(dict(params, n=11))
    return predict(params["n"])


def main():
    check_syntax()
    checked = 0
    for seed in range(24):
        for n in range(10):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert type(params) is dict and set(params) == {"n", "adult", "junior", "bundle"}
            assert params["n"] == n and all(type(x) is int for x in params.values())
            assert all(0 < price <= 1000000 for key, price in params.items() if key != "n")
            assert params["bundle"] < params["adult"] + params["junior"]
            before = params.copy()
            literal, fast = direct(params), specialist(params)
            assert type(literal) is int and type(fast) is int
            assert literal == fast == by_group_size(params), (seed, n, literal, fast)
            assert params == before
            if n == 0:
                assert fast == 0
            elif n == 1:
                assert fast == params["bundle"]
            elif n == 2:
                assert fast == 5 * params["bundle"] + params["adult"] + params["junior"]
            checked += 1
    large = ((0, 10**12), (1, 10**12 - 1), (87143, 10**11 + 17))
    for seed, n in large:
        params = generate(seed, n)
        assert params["n"] == n
        total = specialist(params)
        assert type(total) is int and total == extrapolate(params)
    print("Verified", checked, "small seating layouts and", len(large), "large sums.")


if __name__ == "__main__":
    main()
