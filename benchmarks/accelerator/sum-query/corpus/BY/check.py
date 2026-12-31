"""Verify the query text and compare independent and shared bindings."""

import ast
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (node.value for node in module.body if isinstance(node, ast.Assign)
                and node.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == workload.SOURCE
    assert len(literal.value) <= 800 and literal.value.splitlines() == [literal.value]
    statement, = ast.parse(literal.value).body
    direct, = (node for node in module.body if isinstance(node, ast.FunctionDef)
               and node.name == "direct")
    assert isinstance(statement, ast.Expr) and isinstance(direct.body[-1], ast.Return)
    assert ast.dump(direct.body[-1].value) == ast.dump(statement.value)
    query, = statement.value.args
    assert [loop.iter.id for loop in query.generators] == ["lengths", "lengths2"]


def verify(left, right):
    data = {"lengths": left, "lengths2": right}
    expected = workload.direct(data)
    actual = workload.specialist(data)
    assert type(expected) is int and type(actual) is int
    assert actual == expected, (left, right, expected, actual)
    assert data["lengths"] is left and data["lengths2"] is right
    return actual


def table(rng, targets):
    bound = 1_000_000
    sizes = (-bound, -3, 0, 0, 7, bound)
    rows = []
    for _ in range(rng.randrange(10)):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            size = rng.choice(sizes) if rng.randrange(2) else rng.randint(-bound, bound)
            rows.append((rng.randint(-4, 4), rng.choice(targets), size,
                         rng.randint(-bound, bound)))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    left = ((6, 11, 3, 400), (6, 11, 3, 400), (7, 11, 8, 400), (2, 19, 0, 50))
    right = ((2, 11, 5, 500), (7, 11, 8, 400), (6, 23, 99, 0))
    # At target 11 the gaps are 2 and 5 twice each, then 3 and 0.
    assert verify(left, right) == verify(right, left) == 67
    assert verify(left, left) == verify(left, tuple(list(left))) == 100
    assert verify(right, right) == 18
    assert verify((), left) == verify(right, ()) == verify((), ()) == 0
    assert verify(((1, -1, 10, 9),), ((1, -2, 23, 9),)) == 0
    low = ((1, 0, -1_000_000, 0),) * 9
    high = ((2, 0, 1_000_000, 0),) * 17
    assert verify(low, high) == 9 * 17 * 2_000_000**2

    rng = random.Random(271)
    for _ in range(384):
        targets = (-1_000_000, -2, -1, 0, 1_000_000, rng.randint(-10, 10))
        a = table(rng, targets)
        b = table(rng, targets)
        assert verify(a, b) == verify(b, a)
        assert verify(a, a) == verify(a, tuple(reversed(a)))
    print("Passed source equivalence, hand totals and 384 independent table pairs.")


if __name__ == "__main__":
    main()
