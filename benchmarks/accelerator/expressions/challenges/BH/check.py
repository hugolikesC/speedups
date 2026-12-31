"""Independent enumeration and per-edge partition checks for small fixtures."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
       "*": lambda x, y: True}


def tree(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < n and 0 <= b < 4
        return 1, 1, 1
    x, y, z = tree(a, n)
    u, v, w = tree(b, n)
    return 1 + x + u, 1 + max(y, v), z * w if op == "*" else z + w


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and 1 <= len(label) <= 24
    assert label.isascii() and label.islower() and label.isalpha()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in OPS
    assert any(edge[2] == "!=" for edge in edges)
    assert type(group) is int and 0 <= group < 4
    nodes, depth, terms = tree(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def enumerate_answers(tables, edges, group, expr):
    buckets = {}
    for rows in product(*tables):
        if all(OPS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = buckets.get(key, (0, 0))
            buckets[key] = count + 1, total + value(expr, rows)
    return buckets


def main():
    m = 1_000_000
    expected = {
        "allties": (),
        "balanced": ((-1, 1, -12), (2, 2, 12), (9, 3, 0)),
        "mixed": ((-1, 2, -12), (7, 7, 17)),
        "descendants": ((5, 1, 6), (6, 3, 6), (7, 4, 12)),
        "siblings": ((1, 3, 53), (2, 4, 250), (3, 9, 384)),
        "alternating": ((0, 1, -12), (1, 1, 10)),
        "detached": ((-2, 6, -8), (4, 3, -4)),
        "residue": ((-m, 1, 1), (m, 2047, 2047 * m**4)),
    }
    data = tuple(cases())
    assert len(data) == 8 and data == tuple(cases())
    seen = set()
    for case in data:
        validate(case)
        label, tables, edges, group, expr = case
        assert label not in seen
        seen.add(label)
        unequal = enumerate_answers(tables, edges, group, expr)
        result = tuple((key, *unequal[key]) for key in sorted(unequal))
        assert result == expected[label], (label, result)
        for i, (p, a, op, b) in enumerate(edges):
            if op != "!=":
                continue
            equal_edges = edges[:i] + ((p, a, "==", b),) + edges[i + 1:]
            free_edges = edges[:i] + ((p, a, "*", b),) + edges[i + 1:]
            equal = enumerate_answers(tables, equal_edges, group, expr)
            free = enumerate_answers(tables, free_edges, group, expr)
            assert free.keys() == unequal.keys() | equal.keys()
            for key, pair in free.items():
                c, t = unequal.get(key, (0, 0))
                d, u = equal.get(key, (0, 0))
                assert pair == (c + d, t + u)
    assert seen == set(expected)
    print("Eight exhaustive answers and all complement identities passed")


if __name__ == "__main__":
    main()
