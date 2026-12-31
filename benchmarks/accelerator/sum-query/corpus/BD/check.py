"""Check two independent link bindings using only small synthetic tuples."""

import ast
import inspect
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def syntax():
    text = workload.SOURCE
    assert type(text) is str and len(text) <= 800 and text.splitlines() == [text]
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    direct, = ast.parse(inspect.getsource(workload.direct)).body
    assert isinstance(direct, ast.FunctionDef) and isinstance(direct.body[-1], ast.Return)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct.body[-1].value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    query, = call.args
    assert isinstance(query, ast.GeneratorExp)
    first, second = query.generators
    assert (first.iter.id, second.iter.id) == ("lengths", "lengths2")
    assert first.target.id != second.target.id and not first.ifs
    comparison, = second.ifs
    assert isinstance(comparison, ast.Compare) and len(comparison.ops) == 1
    assert isinstance(comparison.ops[0], ast.Eq)
    right, = comparison.comparators
    assert (comparison.left.value.id, comparison.left.slice.value) == (first.target.id, 1)
    assert (right.value.id, right.slice.value) == (second.target.id, 0)


def verify(left, right, hand=None):
    for table in (left, right):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    data = {"lengths": left, "lengths2": right}
    expected = workload.direct(data)
    result = workload.specialist(data)
    assert type(expected) is int and type(result) is int
    assert result == expected, (data, result, expected)
    if hand is not None:
        assert expected == hand, (expected, hand)
    assert data == {"lengths": left, "lengths2": right}


def examples():
    # Three arrivals connect to three departures through document 2.
    # The starting pairs cost 30, 30 and 25. Destinations cost 10, 20 and 20.
    arrivals = ((1, 2, 10, 20), (1, 2, 10, 20), (3, 2, 5, 20), (2, 4, 20, 7))
    departures = ((2, 1, 20, 10), (2, 2, 20, 20), (2, 2, 20, 20), (6, 7, 11, 11))
    verify(arrivals, departures, 405)
    verify(departures, arrivals, 194)
    verify(arrivals[:3], departures, 405)
    verify(arrivals, departures[:3], 405)
    verify((), (), 0)
    verify((), departures, 0)
    verify(arrivals, (), 0)
    verify(arrivals[:1], departures[-1:], 0)
    loop = ((0, 0, 11, 11),)
    verify(loop, loop, 33)
    cycle = ((1, 2, 10, 20), (2, 1, 20, 10))
    verify(cycle, cycle, 90)
    # The middle size comes from the first binding even if another row
    # describes it differently. A zero sum of final sizes still has two terms.
    verify(((0, -9, 4, 1),), ((-9, 1, 7, -5), (-9, 2, -4, 5)), 10)
    verify(((9, -9, -1_000_000, 0),), ((-9, 9, 1_000_000, -1_000_000),), -2_000_000)


def random_pair(seed):
    rng = Random(13007 + seed)
    ids = (-1_000_000, -25, 0, 3, 7, 1_000_000)
    common = rng.choice(ids)

    def number():
        if rng.randrange(3):
            return rng.randint(-1_000_000, 1_000_000)
        return rng.choice(ids)

    def binding(middle_column):
        rows = []
        for i in range(rng.randrange(13)):
            if i and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [number(), number(), number(), number()]
            if seed % 5:
                row[middle_column] = common if not i or rng.randrange(2) else rng.choice(ids)
            rows.append(tuple(row))
        rng.shuffle(rows)
        return tuple(rows)

    return binding(1), binding(0)


if __name__ == "__main__":
    syntax()
    examples()
    for seed in range(512):
        incoming, outgoing = random_pair(seed)
        verify(incoming, outgoing)
        verify(outgoing, incoming)
    print("Syntax, hand examples and 512 independent pairs in both orders passed")
