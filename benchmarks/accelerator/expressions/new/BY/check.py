"""Check input bounds, physical fit and the material balance on tiny samples."""

from itertools import product
from math import prod
from operator import eq, le
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    n, d, t, left = shape(a)
    m, e, u, right = shape(b)
    return n + m + 1, max(d, e) + 1, t * u if op == "*" else t + u, left | right


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 4
    assert type(group) is int and group == 0
    for divisor, table in enumerate(tables, 1):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("<=", "==")
    assert edges == ((0, 2, "<=", 0), (1, 2, "<=", 0), (0, 0, "==", 0))
    nodes, depth, terms, refs = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 9 and refs == set(range(4))

    pieces, cartons, shippers, kits = tables
    assert all(0 < inner < outer < required and g > 0
               for inner, outer, required, g in cartons)
    assert all(min(row) > 0 for row in shippers + kits)
    max_shipper = max(s[0] for s in shippers)
    max_carton = max(c[0] for c in cartons if c[2] <= max_shipper)
    profiles = {k[0] for k in kits}
    assert all(p in profiles and 0 < side < need <= max_carton and old > 0
               for p, side, need, old in pieces)
    return result


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def shell(small, large):
    # Three nonoverlapping rectangular slabs fill the difference in volume.
    return (large - small) * (large * large + large * small + small * small)


def balance(piece, carton, shipper, kit):
    if piece[0] != kit[0] or carton[0] < piece[2] or shipper[0] < carton[2]:
        return None
    inside = shell(piece[1], carton[0]) * kit[1]
    outside = shell(carton[1], shipper[0]) * kit[2]
    hardware = 1000 * sum((carton[3], shipper[1], kit[3]))
    sealing = shipper[2] * shipper[3] * 1000 // 100
    return piece[3] * 1000 - sum((inside, outside, hardware, sealing))


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 10000
    ops = {"<=": le, "==": eq}
    answers = {}
    for rows in product(*tables):
        expected = balance(*rows)
        fits = all(ops[op](rows[p][a], rows[i][b])
                   for i, (p, a, op, b) in enumerate(edges, 1))
        assert fits == (expected is not None)
        if fits:
            value = evaluate(expr, rows)
            assert type(value) is int and value == expected
            key = rows[0][group]
            count, total = answers.get(key, (0, 0))
            answers[key] = count + 1, total + value
    return answers


def main():
    for seed in (0, 1, 2, 51, 7753):
        for n in (1, 4, 8, 13, 19):
            args = validate(seed, n)
            answers = compare(*args)
            assert answers.keys() == {piece[0] for piece in args[0][0]}

    _, edges, group, expr = validate(153, 8192)
    assert generate(1, 19) != generate(2, 19)
    # Exact fits at both levels. Each smaller box misses by one centimetre.
    cases = (
        ((2, 10, 16, 1000), (3, 10, 16, 500)),
        ((16, 18, 24, 100), (15, 17, 23, 95)),
        ((24, 300, 200, 5), (23, 275, 194, 5)),
        ((2, 30, 20, 10), (3, 30, 20, 10), (2, 30, 20, 10), (4, 30, 20, 10)),
    )
    assert compare(cases, edges, group, expr) == {2: (2, 654560), 3: (1, -172720)}
    for invalid in (0, 8193):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")


if __name__ == "__main__":
    main()
