"""Check expression identity and independent layout bindings on synthetic rows."""

import ast
import builtins
from keyword import iskeyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (s.value for s in function.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(returned)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    first, second = gen.generators
    assert not first.ifs and not first.is_async and not second.is_async
    assert first.iter.id == "layout" and second.iter.id == "layout2"
    names = {first.iter.id, second.iter.id, first.target.id, second.target.id}
    assert len(names) == 4
    for name in names:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not iskeyword(name) and not hasattr(builtins, name)

    def fields(node, index):
        assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and node.slice.value == index
        return node.value.id

    condition, = second.ifs
    assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
    assert isinstance(condition.ops[0], ast.Eq)
    assert fields(condition.left, 2) == first.target.id
    assert fields(condition.comparators[0], 2) == second.target.id
    assert isinstance(gen.elt, ast.BinOp) and isinstance(gen.elt.op, ast.Mult)
    for difference in (gen.elt.left, gen.elt.right):
        assert isinstance(difference, ast.BinOp) and isinstance(difference.op, ast.Sub)
        assert fields(difference.left, 3) == first.target.id
        assert fields(difference.right, 3) == second.target.id


def sample(rng, size):
    bounds = (-1_000_000, -2, -1, 0, 1, 2, 1_000_000)
    rows = []
    for i in range(size):
        if i and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
            continue
        identifier = rng.choice(bounds)
        path = rng.randint(-1_000_000, 1_000_000)
        depth = rng.choice(bounds) if rng.randrange(4) else rng.randint(-30, 30)
        width = rng.choice(bounds) if rng.randrange(2) else rng.randint(-1_000_000, 1_000_000)
        rows.append((identifier, path, depth, width))
    rng.shuffle(rows)
    return tuple(rows)


def compare(left, right, known=None):
    assert len(left) * len(right) <= 256
    for rows in (left, right):
        assert type(rows) is tuple
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    data = {"layout": left, "layout2": right}
    expected = direct(data)
    if known is not None:
        assert expected == known
    actual = specialist(data)
    assert type(actual) is int and actual == expected >= 0, (data, actual, expected)
    assert data["layout"] is left and data["layout2"] is right
    return actual


def examples():
    a = ((10, 100, 2, 30), (10, 100, 2, 30), (10, 110, 2, 90),
         (12, 3, -1, 10), (40, 2, 100, 7))
    b = ((10, 5, 2, 50), (99, 14, -1, -10), (12, 50, 4, 90))
    # Two 20-byte gaps, one 40-byte gap and one 20-byte gap at the other depth.
    compare(a, b, 2800)
    compare(b, a, 2800)
    compare(a, a, 14400)
    compare(a, tuple(list(a)), 14400)
    compare(a, a[::-1], 14400)
    compare((), b, 0)
    compare(a, (), 0)
    compare((), (), 0)
    compare(a, ((10, 100, 8, 901),), 0)
    # Equal cardinalities and the same document ID do not imply equal widths.
    compare(((0, 8, 0, 7),), ((0, 8, 0, 21),), 196)


def main():
    syntax()
    examples()
    for seed in range(512):
        rng = Random(seed)
        left = sample(rng, rng.randrange(13))
        right = sample(rng, rng.randrange(13))
        total = compare(left, right)
        compare(right[::-1], left[::-1], total)
        if seed % 7 == 0:
            compare(left, left)
            compare(right, right)
    # Closed form for a repeated depth. Do not expand these pairs.
    n = 2400
    data = {"layout": ((1, 0, 40, -1_000_000),) * n,
            "layout2": ((1, 0, 40, 1_000_000),) * n}
    actual = specialist(data)
    assert type(actual) is int and actual == n * n * 2_000_000**2 > 2**64
    print("Syntax, 512 independent pairs, swaps, shared inputs and the large total passed.")


if __name__ == "__main__":
    main()
