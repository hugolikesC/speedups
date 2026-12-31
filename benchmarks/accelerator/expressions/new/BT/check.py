"""Check the input contract and independently account for energy use."""

from itertools import product
from math import prod
from operator import add, eq, ge, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


FORMULA = {"+": add, "-": sub, "*": mul}
PREDICATE = {"==": eq, ">=": ge}


def shape(expr, seen):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        seen.add(a)
        return 1, 1, 1
    assert op in FORMULA
    i, h, u = shape(a, seen)
    j, k, v = shape(b, seen)
    return i + j + 1, 1 + max(h, k), u * v if op == "*" else u + v


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return FORMULA[op](value(a, rows), value(b, rows))


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 32768
    result = {}
    for rows in product(*tables):
        matched = all(PREDICATE[op](rows[p][a], rows[i][b])
                      for i, (p, a, op, b) in enumerate(edges, 1))
        model, storage, base, flash = rows[0]
        shots, awake, display, lit = rows[1]
        body, socket, capture, screen = rows[2]
        mwh, percent, packs, plug = rows[3]
        assert matched == (body == model and plug == socket and shots <= storage)
        if not matched:
            continue
        assert rows[0][group] == model
        use = (awake - display) * base + display * (base + screen)
        use += (shots - lit) * capture + lit * (capture + flash)
        margin = mwh * packs * 3600 * percent // 100 - use
        assert margin == value(expr, rows)
        count, total = result.get(model, (0, 0))
        result[model] = count + 1, total + margin
    return tuple((model, *result[model]) for model in sorted(result))


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 4 and job == generate(seed, n)
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == ((n + 3) // 4, n, (n + 31) // 32, (n + 7) // 8)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(shots >= lit and awake >= display for shots, awake, display, lit in tables[1])
    assert all(0 < health <= 100 for _, health, _, _ in tables[3])
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(op) is str and op in PREDICATE
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
    assert {edge[2] for edge in edges} == set(PREDICATE)
    seen = set()
    nodes, depth, terms = shape(expr, seen)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and seen == {0, 1, 2, 3}
    if n <= 65:
        compare(*job)
    return edges, group, expr


def main():
    for seed in (1, 2, 97):
        for size in (1, 5, 12, 33, 65):
            check(seed, size)
    edges, group, expr = check(11, 8192)
    # A full card fits exactly. Two battery choices cancel and a pair tie at zero.
    sample = (
        ((2, 100, 1000, 2000), (3, 99, 1000, 2000)),
        ((100, 30000, 3000, 100),),
        ((2, 7, 4000, 600), (3, 7, 4000, 600)),
        ((10000, 85, 1, 7), (10000, 95, 1, 7), (10000, 95, 1, 8))
        + ((10000, 90, 1, 7),) * 2,
    )
    assert compare(sample, edges, group, expr) == ((2, 4, 0),)


if __name__ == "__main__":
    main()
