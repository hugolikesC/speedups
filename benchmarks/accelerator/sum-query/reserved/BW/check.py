"""Check the literal query and an independent tally of service completions."""

import ast
import builtins
from collections import Counter, defaultdict
from inspect import getsource
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("arrivals", "departures", "records", "turnarounds")


def shape(node, rows):
    if isinstance(node, ast.Subscript):
        assert node.value.id in rows
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, p = shape(node.left, rows)
    b, k, q = shape(node.right, rows)
    return 1 + a + b, 1 + max(h, k), p * q if isinstance(node.op, ast.Mult) else p + q


def syntax():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(getsource(direct)).body
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    call = statement.value
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loops = gen.generators
    assert tuple(g.iter.id for g in loops) == TABLES
    rows = {g.target.id for g in loops}
    names = rows.union(TABLES)
    assert len(names) == 8 and names.isdisjoint(vars(builtins))
    assert all(name[0].isalpha() and name.isascii() for name in names)
    assert not loops[0].ifs and not loops[-1].ifs
    for loop in loops[1:3]:
        condition, = loop.ifs
        comparison, = condition.ops
        assert isinstance(comparison, ast.Eq)
        assert condition.left.value.id == loop.target.id
        assert condition.comparators[0].value.id == loops[0].target.id
    nodes, depth, terms = shape(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def validate(data, n):
    assert type(data) is dict and data.keys() == set(TABLES)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    incoming = Counter(row[0] for row in data["arrivals"])
    outgoing = Counter(row[0] for row in data["departures"])
    assert incoming == outgoing
    assert {row[1] for row in data["arrivals"]} == {row[0] for row in data["records"]}
    if n >= 16:
        assert any(incoming[key] >= 2 and outgoing[key] >= 2 for key in incoming)


def completion_score(data):
    # First combine the observations into a histogram of ready times per trip.
    ready = defaultdict(Counter)
    for trip, arrival, days, _ in data["records"]:
        for _, duration, runs, _ in data["turnarounds"]:
            ready[trip][arrival + duration] += days * runs

    # Score each ready time against the entire outbound window at once.
    totals = defaultdict(lambda: [0, 0, 0])
    for window, _, minute, _ in data["departures"]:
        triple = totals[window]
        triple[0] += 1
        triple[1] += minute
        triple[2] += minute ** 2
    score = 0
    for window, trip, _, _ in data["arrivals"]:
        count, total, squares = totals[window]
        for minute, weight in ready[trip].items():
            score += weight * (squares + count * minute ** 2 - 2 * minute * total)
    return score


def main():
    syntax()
    # Only the first arrival has matching departures. Six observations
    # finish at minute 110 and two at 120. The departures are at 115 and 130.
    hand = {"arrivals": ((1, 7, 90, 1), (2, 7, 90, 1)),
            "departures": ((1, 11, 115, 2), (1, 12, 130, 4)),
            "records": ((7, 100, 2, 6), (8, 110, 3, 7)),
            "turnarounds": ((1, 10, 3, 4), (2, 20, 1, 3))}
    assert direct(hand) == completion_score(hand) == 2800

    for seed in (-19, 0, 1, 5, 14, 837, 11302, 1 << 31):
        for n in (1, 2, 3, 4, 5, 7, 9, 12):
            data = generate(seed, n)
            assert generate(seed, n) == data
            validate(data, n)
            result = direct(data)
            assert type(result) is int and result == completion_score(data), (seed, n)
    for n in (16, 37, 128):
        data = generate(516, n)
        validate(data, n)
        assert generate(516, n) == data
    largest = generate(97, 8192)
    assert largest.keys() == set(TABLES)
    assert all(type(rows) is tuple and len(rows) == 8192 for rows in largest.values())


if __name__ == "__main__":
    main()
