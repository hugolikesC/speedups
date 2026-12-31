"""Validate the query and reconcile small bookings with itemized bills."""

import ast
from collections import Counter
from inspect import getsource
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, generate


def shape(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, d, x = shape(node.left)
    b, e, y = shape(node.right)
    return a + b + 1, max(d, e) + 1, x * y if isinstance(node.op, ast.Mult) else x + y


def syntax():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    query = ast.parse(SOURCE).body[0].value
    statement = ast.parse(getsource(direct)).body[0].body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(query) == ast.dump(statement.value)
    assert query.func.id == "sum" and len(query.args) == 1
    comp = query.args[0]
    assert isinstance(comp, ast.GeneratorExp)
    assert [g.iter.id for g in comp.generators] == ["trips", "buses", "sessions", "lessons"]
    assert [len(g.ifs) for g in comp.generators] == [0, 1, 1, 1]
    assert isinstance(comp.generators[2].ifs[0].ops[0], ast.GtE)
    nodes, depth, terms = shape(comp.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(data, n):
    assert type(data) is dict and set(data) == {"trips", "buses", "sessions", "lessons"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert all(1 <= hires <= count <= 32 for _, count, hires, _ in data["trips"])


def reconcile(data):
    # For one trip and one feasible slot, each bus fare appears on every
    # instructor's bill and vice versa. Sum those separate invoices.
    balance = 0
    for school, pupils, pairs, budget in data["trips"]:
        fares = [fixed + per_pupil * pupils for origin, fixed, per_pupil, _ in data["buses"]
                 if origin == school]
        for day, places, entry, hire in data["sessions"]:
            if pupils > places:
                continue
            tuition = [fixed + extra * pupils for date, fixed, extra, _ in data["lessons"]
                       if date == day]
            rink_bill = entry * pupils + hire * pairs
            balance += len(fares) * len(tuition) * (budget - rink_bill)
            balance -= len(fares) * sum(tuition) + len(tuition) * sum(fares)
    return balance


def check():
    syntax()
    # The exact-fit slot has two bus prices and two equal teaching bids.
    # The other slots lack space or a teaching bid.
    hand = {
        "trips": ((7, 12, 8, 38000), (9, 20, 18, 50000), (8, 24, 17, 70000)),
        "buses": ((7, 12000, 100, 1), (7, 14000, 150, 2), (8, 12000, 100, 3)),
        "sessions": ((23, 12, 800, 300), (24, 11, 650, 250), (25, 32, 750, 300)),
        "lessons": ((23, 10000, 100, 1), (23, 10000, 100, 2), (24, 6000, 75, 3)),
    }
    schema(hand, 3)
    assert direct(hand) == reconcile(hand) == 2 * (1600 - 1000)
    for seed in (-7, 0, 1, 3, 8, 103, 32187, 2**80 + 1):
        for n in range(1, 11):
            data = generate(seed, n)
            schema(data, n)
            assert generate(seed, n) == data
            actual = direct(data)
            assert type(actual) is int and actual == reconcile(data)
        for n in (16, 41, 128):
            data = generate(seed, n)
            schema(data, n)
            for first, second in (("trips", "buses"), ("sessions", "lessons")):
                a = Counter(row[0] for row in data[first])
                b = Counter(row[0] for row in data[second])
                assert a.keys() == b.keys() and min(a.values()) >= 2 and min(b.values()) >= 2
    schema(generate(14, 8192), 8192)


if __name__ == "__main__":
    check()
