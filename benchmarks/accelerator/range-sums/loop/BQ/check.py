"""Compare the expression, discrete tick distances and a large exact sum."""

import ast
import builtins
import keyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def formula_size(node, indices):
    if isinstance(node, ast.Name):
        return 1, 1, int(node.id in indices)
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 0
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = formula_size(node.left, indices)
    d, e, f = formula_size(node.right, indices)
    return a + d + 1, 1 + max(b, e), c * f if isinstance(node.op, ast.Mult) else c + f


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in tree.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr) and isinstance(fn.body[-1], ast.Return)
    query = statement.value
    assert ast.dump(query) == ast.dump(fn.body[-1].value)
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp)
    outer, inner = gen.generators
    assert outer.iter.args[0].id == "n"
    stop = inner.iter.args[0]
    assert isinstance(stop.op, ast.Add) and stop.left.id == outer.target.id
    assert stop.right.value == 2
    for clause in (outer, inner):
        assert not clause.ifs and not clause.is_async
        assert clause.iter.func.id == "range" and len(clause.iter.args) == 1
        assert not clause.iter.keywords
    indices = {outer.target.id, inner.target.id}
    names = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    params = names - indices - {"range"}
    assert len(indices) == 2 and params == {"n", "scale", "lag"}
    for name in params | indices:
        assert name[0].isalpha() and not keyword.iskeyword(name) and name not in vars(builtins)
    count, depth, degree = formula_size(gen.elt, indices)
    assert count <= 50 and depth <= 16 and degree + 2 <= 9


def by_ticks(params):
    # Simulate each tick. During a braking tick the speed decreases
    # uniformly, so the distance equals the mean of the endpoint speeds.
    step = 2 * params["scale"]
    total = 0
    for notch in range(1, params["n"] + 1):
        for delay in range(notch + 1):
            speed = notch * step
            for _ in range(params["lag"] + delay):
                total += speed
            while speed:
                next_speed = speed - step
                total += (speed + next_speed) // 2
                speed = next_speed
    return total


def by_differences(params):
    # Quadratic distances and two affine loops give degree at most four
    # in n. Recover that polynomial from small tick simulations.
    values = [by_ticks(dict(params, n=k)) for k in range(7)]
    result = 0
    for order in range(5):
        result += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return result


if __name__ == "__main__":
    syntax()
    hand = {"n": 2, "scale": 1, "lag": 2}
    assert direct(hand) == specialist(hand) == by_ticks(hand) == 5 + 7 + 12 + 16 + 20
    cases = 0
    settings = set()
    for seed in (*range(23), -37, 2**80):
        for n in range(11):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert params.keys() == {"n", "scale", "lag"}
            assert all(type(x) is int for x in params.values())
            assert params["n"] == n and 1 <= params["scale"] <= 4 and 0 <= params["lag"] <= 7
            settings.add((params["scale"], params["lag"]))
            actual = specialist(params)
            assert type(actual) is int and actual == direct(params) == by_ticks(params)
            cases += 1
    assert cases >= 180 and len(settings) > 1
    # Check every possible template, including settings not sampled
    # by the seed list. Five points determine both quartics.
    for scale in range(1, 5):
        for lag in range(8):
            for size in range(7):
                params = {"n": size, "scale": scale, "lag": lag}
                assert specialist(params) == direct(params) == by_ticks(params)
    for seed, n in ((7, 10**12), (-61, 10**12 - 1), (21, 2**39 + 1)):
        params = generate(seed, n)
        assert specialist(params) == by_differences(params)
    print("Small generated checks", cases)
    print("Hand example and three large checks passed")
