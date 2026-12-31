"""Verify the museum placement generator and its arithmetic at small sizes."""

import operator
from itertools import product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}
COMPARISONS = {"==": operator.eq, "<=": operator.le}


def bounded(x, low, high):
    return type(x) is int and low <= x <= high


def shape(expr, columns):
    """Count nodes, depth and terms before any simplification."""
    if type(expr) is int:
        assert bounded(expr, -1_000_000, 1_000_000)
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert bounded(left, 0, 3) and bounded(right, 0, 3)
        columns.add((left, right))
        return 1, 1, 1
    assert op in ARITHMETIC
    a, h, x = shape(left, columns)
    b, k, y = shape(right, columns)
    return a + b + 1, max(h, k) + 1, x * y if op == "*" else x + y


def validate(payload, n):
    assert type(payload) is tuple and len(payload) == 4
    tables, edges, group, expr = payload
    assert type(tables) is tuple and len(tables) == 4
    for table, stride in zip(tables, (1, 8, 4, 32)):
        assert type(table) is tuple and len(table) == (n + stride - 1) // stride
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(bounded(v, -1_000_000, 1_000_000) for v in row)
    assert all(0 <= reduced <= people and price >= 100
               for _, people, reduced, price in tables[0])
    assert all(available + reserved in (45, 60, 75, 90)
               for available, reserved, _, _ in tables[2])
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert bounded(parent, 0, child - 1)
        assert bounded(a, 0, 3) and bounded(b, 0, 3)
        assert type(op) is str and op in COMPARISONS
    assert edges == ((0, 0, "==", 0), (1, 1, "<=", 0), (0, 1, "<=", 0))
    assert type(group) is int and group == 0
    columns = set()
    nodes, depth, terms = shape(expr, columns)
    assert columns == {(i, k) for i in range(4) for k in (1, 2, 3)}
    assert nodes <= 95 and depth <= 32 and terms == 10


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](evaluate(a, rows), evaluate(b, rows))


def placement(booking, edition, slot, cart):
    """Price a single placement from a bill of separate charges."""
    requested, listeners, reduced, fare = booking
    offered, minutes, royalty, licence = edition
    available, handover, attendants, wage = slot
    receivers, dispatch, rent, cover = cart
    if requested != offered or minutes > available or listeners > receivers:
        return None
    sales = (listeners - reduced) * fare + reduced * (fare - 100)
    rights = licence + listeners * royalty
    payroll = attendants * wage * (minutes + handover)
    equipment = dispatch + rent * (minutes + handover) + listeners * cover
    return requested, sales - rights - payroll - equipment


def direct(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    totals = {}
    for rows in product(*tables):
        expected = placement(*rows)
        matched = all(COMPARISONS[op](rows[p][a], rows[i][b])
                      for i, (p, a, op, b) in enumerate(edges, 1))
        assert matched == (expected is not None), rows
        if matched:
            key, margin = rows[0][group], evaluate(expr, rows)
            assert (key, margin) == expected, (rows, expected, key, margin)
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + margin
    return tuple((k, *totals[k]) for k in sorted(totals))


def boundaries(edges, group, expr):
    # Two identical bookings can each earn 800 or lose 800. The longer
    # edition and smaller cart miss by one. Profiles 8 and 9 cannot book.
    tables = (
        ((7, 10, 2, 400), (7, 10, 2, 400), (1, 10, 0, 400),
         (8, 10, 0, 500), (9, 11, 1, 400)),
        ((7, 45, 40, 200), (7, 46, 40, 200), (1, 45, 40, 200), (9, 45, 40, 200)),
        ((45, 5, 1, 40), (45, 5, 2, 36)),
        ((10, 100, 4, 10), (9, 100, 4, 10)),
    )
    assert direct(tables, edges, group, expr) == ((1, 2, 400), (7, 4, 0))
    no_fit = tables[:3] + (tables[3][1:],)
    assert direct(no_fit, edges, group, expr) == ()


def main():
    # A fixed replay example lets each interpreter check the same input.
    assert generate(57, 3)[0] == (
        ((0, 23, 21, 375), (0, 22, 0, 375), (0, 28, 26, 350)),
        ((0, 25, 37, 450),), ((50, 10, 1, 45),), ((30, 100, 9, 13),),
    )
    for invalid in (False, 0, 8193):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    boundaries(*generate(0, 1)[1:])
    for seed in (0, 1, 6, 13, 27, 44, 101, 991):
        for n in (1, 2, 5, 9, 17, 29, 33):
            payload = generate(seed, n)
            validate(payload, n)
            assert payload == generate(seed, n)
            direct(*payload)
    large = generate(701, 8192)
    validate(large, 8192)
    assert large == generate(701, 8192)
    print("Passed 56 tiny cases, boundary checks and a repeat at 8192 bookings.")


if __name__ == "__main__":
    main()
