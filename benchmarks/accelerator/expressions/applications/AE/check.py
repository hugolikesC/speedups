"""Check the grouped expression against a direct reminder dispatch model."""

import sys
from itertools import product
from math import prod
from operator import eq, ge
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n, d, t = dimensions(a)
    m, e, u = dimensions(b)
    return 1 + n + m, 1 + max(d, e), t * u if op == "*" else t + u


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = evaluate(a, rows)
    y = evaluate(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 26_000
    matches = {}
    operators = {">=": ge, "==": eq}
    for rows in product(*tables):
        if all(operators[op](rows[p][a], rows[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            matches.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(matches.items()))


def direct(tables):
    starts, notices, profiles = tables
    routes = {contact: (first, extra) for contact, _, first, extra in profiles}
    assert len(profiles) == len(routes)
    groups = {}
    for minute, cutoff, warmup, gateway in starts:
        for release, contact, titles, allowance in notices:
            if release > cutoff:
                continue
            first, extra = routes[contact]
            completion = cutoff + warmup + gateway + first
            for _ in range(titles - 1):
                completion += extra
            waiting = completion - release
            row = groups.setdefault(minute, [0, 0])
            row[0] += 1
            for _ in range(titles):
                row[1] += allowance - waiting
    return tuple((minute, *groups[minute]) for minute in sorted(groups))


def check(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 4 and data == generate(seed, n)
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(edges) is tuple and edges == ((0, 1, ">=", 0), (1, 1, "==", 0))
    for edge in edges:
        assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
    assert type(group) is int and group == 0
    nodes, depth, terms = dimensions(expr)
    assert nodes <= 95 and depth <= 32 and terms == 8
    starts, notices, profiles = tables
    assert len(notices) == n
    assert len(starts) == min(4, n) * max(1, n // 32)
    assert all(cutoff == 60 * minute for minute, cutoff, _, _ in starts)
    ids = {contact for contact, _, _, _ in profiles}
    assert len(ids) == len(profiles)
    assert all(contact in ids and release <= starts[-1][1] and titles > 0
               for release, contact, titles, _ in notices)
    if n <= 65:
        answer = direct(tables)
        assert answer == exhaustive(*data)
        assert answer[-1][1] == min(n, 4) * n
    return edges, group, expr


if __name__ == "__main__":
    for seed in (1, 2, -93):
        for n in (1, 6, 17, 32, 65):
            check(seed, n)
    schema = check(5, 8192)
    # Exactly on time at minute one. At minute two two late titles lose 100
    # title-seconds in total and one early title gains 35.
    hand = (((1, 60, 5, 5), (2, 120, 0, 0)),
            ((60, 21, 2, 20), (61, 22, 1, 100)),
            ((21, 2, 7, 3), (22, 0, 6, 0)))
    assert direct(hand) == exhaustive(hand, *schema) == ((1, 1, 0), (2, 2, -65))
    print("Passed generated, direct dispatch, boundary and full size checks.")
