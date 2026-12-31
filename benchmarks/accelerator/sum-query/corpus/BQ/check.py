"""Verify the source, a small link graph and independent input bindings."""

import ast
import sys
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def syntax():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in tree.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    result, = (node.value for node in fn.body if isinstance(node, ast.Return))
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    call = expression.value
    assert ast.dump(result) == ast.dump(call)
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    left, right = gen.generators
    assert (left.iter.id, right.iter.id) == ("traffic", "traffic2")
    assert not left.ifs and len(right.ifs) == 1
    assert isinstance(right.ifs[0].ops[0], ast.Eq)


def compare(first, second, expected=None):
    data = {"traffic": first, "traffic2": second}
    for table in (first, second):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    reference = direct(data)
    answer = specialist(data)
    assert type(answer) is int and answer == reference, (data, reference, answer)
    if expected is not None:
        assert answer == expected
    assert data["traffic"] is first and data["traffic2"] is second
    return answer


def link_graph():
    directory = {5: 0, 8: 0, 10: 9, 13: 42}
    arcs = ((5, 10), (8, 10), (10, 8), (10, 13), (13, 5), (5, 8))
    rows = tuple((folder, page, sum(a == page for a, b in arcs),
                  sum(b == page for a, b in arcs))
                 for page, folder in directory.items())
    # An arriving link and a departing link may use different pages.
    pairs = sum(directory[target] == directory[source]
                for _, target in arcs for source, _ in arcs)
    assert pairs == 14
    compare(rows, rows, pairs)
    compare(rows, rows[::-1], pairs)
    compare(rows, tuple(list(rows)), pairs)


def boundaries():
    first = ((0, 77, 100, 2), (700000, 1, 99, -3), (0, 77, 100, 2), (5, 1, -2, -10))
    second = ((0, 77, 5, 123), (0, 34, 3, 99), (700000, 2, 4, 17))
    compare(first, second, 4 * 8 - 3 * 4)
    compare(first, second + ((-1, 0, 4, 5),) * 2, 20)
    compare(first, (), 0)
    compare((), second, 0)
    compare((), (), 0)
    cancellation = ((0, 2, 17, 8), (0, 2, 17, -8))
    compare(cancellation, second, 0)
    compare(cancellation, cancellation, 0)
    diagonal = ((1_000_000, 0, -1_000_000, 1_000_000),)
    compare(diagonal, diagonal, -(10**12))


def random_table(seed):
    rng = Random(seed)
    pool = (-1_000_000, -41, -3, 0, 0, 2, 8, 1_000_000)
    rows = []
    for _ in range(rng.randrange(11)):
        folder = rng.choice(pool) if rng.randrange(4) else rng.randint(-1_000_000, 1_000_000)
        page = rng.choice((0, 2, 2, 71, rng.randint(-1_000_000, 1_000_000)))
        rows.append((folder, page, rng.choice(pool), rng.randint(-1_000_000, 1_000_000)))
    if rows and rng.randrange(2):
        rows.append(rng.choice(rows))
    rng.shuffle(rows)
    return tuple(rows)


if __name__ == "__main__":
    syntax()
    link_graph()
    boundaries()
    for i in range(400):
        arrivals = random_table(2 * i)
        departures = random_table(2 * i + 1)
        total = compare(arrivals, departures)
        compare(arrivals[::-1], departures[::-1], total)
        compare(departures, arrivals)
        same = compare(arrivals, arrivals)
        compare(arrivals, arrivals[::-1], same)
    print("Source, link pairs, boundary cases and 400 independent table pairs passed.")
