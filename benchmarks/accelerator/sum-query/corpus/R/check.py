"""Check the expression and both independent and shared table bindings."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def syntax():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    decl, = [s for s in module.body if isinstance(s, ast.Assign)]
    assert decl.targets[0].id == "SOURCE" and isinstance(decl.value, ast.Constant)
    source = workload.SOURCE
    assert source == decl.value.value and source.splitlines() == [source] and len(source) <= 800
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    stmt, = ast.parse(source).body
    assert isinstance(stmt, ast.Expr) and isinstance(fn.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(fn.body[-1].value)
    assert stmt.value.func.id == "sum"
    gen, = stmt.value.args
    assert isinstance(gen, ast.GeneratorExp)
    assert [(g.iter.id, g.target.id) for g in gen.generators] == [
        ("sections", "first"), ("sections2", "second")
    ]


def compare(left, right, expected=None):
    data = {"sections": left, "sections2": right}
    reference = workload.direct(data)
    answer = workload.specialist(data)
    assert type(reference) is int and type(answer) is int
    assert reference == answer, (left, right, reference, answer)
    if expected is not None:
        assert reference == expected, (reference, expected)
    assert data["sections"] is left and data["sections2"] is right
    return reference


def fixtures():
    # Equal document IDs can occur across folders. Both duplicate pairs count.
    left = ((51, 4, 3, 15), (51, 4, 3, 15), (0, 9, 7, 4))
    right = ((51, 9, 1, 5), (30, 4, 6, 7), (30, 4, 6, 7))
    compare(left, right, 2 * 20 - 2 * 3)
    compare(left, (), 0)
    compare((), right, 0)
    compare((), (), 0)
    compare(left[:2], right[1:], 0)
    shared = ((1, 0, 2, 12), (2, 1, 5, 8), (3, 1, 1, 6))
    compare(shared, shared, 2 * (-12 + 6))
    separate = tuple(list(shared))
    assert separate is not shared
    compare(shared, separate, -12)
    high = (0, 1000000, 1000000, 1000000)
    low = (0, -1000000, -1000000, -1000000)
    compare((high,), (low, low), 8_000_000_000_000)


def synthetic(rng, n):
    rows = []
    for _ in range(n):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append((rng.randrange(-2, 4), rng.choice((-999991, -3, 0, 7, 999983)),
                         rng.randrange(-10, 11), rng.randrange(-700, 701)))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    syntax()
    fixtures()
    rng = Random(70541)
    for i in range(512):
        left = synthetic(rng, rng.randrange(1, 14))
        right = synthetic(rng, rng.randrange(1, 14))
        expected = compare(left, right)
        compare(right, left, expected)
        if i % 8 == 0:
            compare(left, left)
            compare((), right, 0)
            compare(left, (), 0)
            compare(left, right + right, 2 * expected)
            compare(left[::-1], right[::-1], expected)
    print("Passed syntax, hand totals and 512 independent table pairs.")


if __name__ == "__main__":
    main()
