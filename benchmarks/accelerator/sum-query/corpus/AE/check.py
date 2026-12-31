"""Check both input bindings on small synthetic document link tables."""

import ast
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def syntax():
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    definition, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    result, = (stmt.value for stmt in definition.body if isinstance(stmt, ast.Return))
    assert SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert ast.dump(result) == ast.dump(statement.value)
    assert isinstance(result, ast.Call) and result.func.id == "sum"
    body, = result.args
    assert isinstance(body, ast.GeneratorExp)
    first, second = body.generators
    assert (first.iter.id, second.iter.id) == ("lengths", "lengths2")
    assert not first.ifs and len(second.ifs) == 1
    assert isinstance(second.ifs[0].ops[0], ast.Eq)


def compare(left, right, expected=None):
    for rows in (left, right):
        assert type(rows) is tuple
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    data = {"lengths": left, "lengths2": right}
    result = specialist(data)
    assert type(result) is int and result == direct(data), (data, result)
    if expected is not None:
        assert result == expected, (data, result, expected)
    return result


def examples():
    # At page 10 the two incoming changes sum to 10 and the outgoing ones to 4.
    # At page 12 the two changes have opposite signs.
    incoming = ((7, 10, 80, 100), (8, 10, 110, 100), (9, 12, 80, 150))
    outgoing = ((10, 20, 100, 128), (10, 21, 100, 76), (12, 2, 150, 140))
    compare(incoming, outgoing, 40 - 700)
    compare(incoming * 2, outgoing, -1320)
    compare(incoming, outgoing * 3, -1980)
    compare(incoming, (), 0)
    compare((), outgoing, 0)
    compare(incoming, incoming, 0)
    cycle = ((1, 2, 10, 13), (2, 1, 13, 10))
    compare(cycle, cycle, -18)
    # No shared-size or ID uniqueness assumption, even at the numeric limits.
    x = ((-9, 0, -1_000_000, 1_000_000),) * 2
    y = ((0, -8, -1_000_000, 1_000_000),) * 3
    compare(x, y, 6 * 2_000_000 ** 2)
    compare(((1, 2, 4, 3), (1, 2, 4, 5)), ((2, 3, 3, 2),), 0)


def draw_table(rng):
    ids = (-1_000_000, -11, 0, 0, 3, 9, 1_000_000)
    rows = []
    for _ in range(rng.randrange(13)):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            a = rng.choice(ids)
            b = rng.choice(ids)
            size = rng.randint(-1_000_000, 1_000_000)
            target = rng.choice((size, -1_000_000, 1_000_000, rng.randint(-50, 50)))
            rows.append((a, b, size, target))
    rng.shuffle(rows)
    return tuple(rows)


def reverse(rows):
    return tuple((target, source, end, start) for source, target, start, end in reversed(rows))


if __name__ == "__main__":
    syntax()
    examples()
    for seed in range(384):
        rng = Random(seed)
        first = draw_table(rng)
        second = draw_table(rng)
        answer = compare(first, second)
        # Reversing both links reverses both signs and exchanges their order.
        compare(reverse(second), reverse(first), answer)
    print("Passed source, fixed examples, 384 independent pairs and their reversals.")
