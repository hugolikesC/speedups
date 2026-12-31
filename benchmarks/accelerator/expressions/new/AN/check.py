"""Check the generated contracts and independently price small selections."""

from itertools import product
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
MATCH = {"==": operator.eq, ">=": operator.ge}


def bounded(x, lo=-1000000, hi=1000000):
    assert type(x) is int and lo <= x <= hi, x


def inspect_expr(expr, used, depth=1):
    assert depth <= 32
    if type(expr) is int:
        bounded(expr)
        return 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        bounded(left, 0, 3)
        bounded(right, 0, 3)
        used.add(left)
        return 1, 1
    assert op in ARITH
    ln, lt = inspect_expr(left, used, depth + 1)
    rn, rt = inspect_expr(right, used, depth + 1)
    return 1 + ln + rn, lt * rt if op == "*" else lt + rt


def validate(job, n):
    assert type(job) is tuple and len(job) == 4
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    for table, divisor in zip(tables, (1, 4, 2, 16)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        assert 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            for field in row:
                bounded(field)
    bounded(group, 0, 3)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    ops = set()
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        bounded(p, 0, i - 1)
        bounded(a, 0, 3)
        bounded(b, 0, 3)
        assert type(op) is str and op in MATCH
        ops.add(op)
    assert ops == {"==", ">="}
    used = set()
    nodes, terms = inspect_expr(expr, used)
    assert nodes <= 95 and terms == 8 and used == set(range(4))

    prints, rails, bids, packs = tables
    assert {p[3] for p in prints} <= {r[0] for r in rails}
    assert {r[3] for r in rails} == {b[2] for b in bids}
    assert min(r[2] for r in rails) >= packs[0][3]


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return ARITH[op](evaluate(x, rows), evaluate(y, rows))


def manual_quote(rows):
    width, height, collection, finish = rows[0]
    shade, border, depth, sku = rows[1]
    loss, per_metre, product_id, fittings = rows[2]
    glass, backing, pads, thickness = rows[3]
    if finish != shade or sku != product_id or thickness > depth:
        return None

    # Price each cut and each sheet separately in millionths of a cent.
    cost = 1000000 * fittings + 1000000 * pads
    for side in (width, height, width, height):
        cut = border + side + border + loss
        cost += cut * per_metre * 1000
    cost += glass * width * height
    cost += backing * width * height
    return collection, cost


def check_small(job, coverage):
    tables, edges, group, expr = job
    counts = {}
    for rows in product(*tables):
        expected = manual_quote(rows)
        tests = tuple(MATCH[op](rows[p][a], rows[i][b])
                      for i, (p, a, op, b) in enumerate(edges, 1))
        assert all(tests) == (expected is not None)
        if not all(tests):
            if tests.count(False) == 1:
                coverage.add(tests.index(False))
            continue
        key = rows[0][group]
        amount = evaluate(expr, rows)
        assert (key, amount) == expected
        coverage.add("snug" if rows[1][2] == rows[3][3] else "roomy")
        count, cost = counts.get(key, (0, 0))
        counts[key] = (count + 1, cost + amount)
    assert counts.keys() == {r[2] for r in tables[0]}
    return counts


def main():
    coverage = set()
    for seed in (1, 2, -11, 739):
        for n in (1, 4, 13, 17, 24):
            job = generate(seed, n)
            assert job == generate(seed, n)
            validate(job, n)
            counts = check_small(job, coverage)
            if seed == n == 1:
                # 1348 mm at 1238 cents/m, 72000 mm² at 2762 cents/m²,
                # plus 208 cents for fittings and pads.
                assert counts == {1: (1, 2075688000)}
    assert coverage == {0, 1, 2, "snug", "roomy"}
    large = generate(13, 8192)
    assert large == generate(13, 8192)
    validate(large, 8192)
    assert len(set(large[0][0])) < 8192
    print("All framing checks passed.")


if __name__ == "__main__":
    main()
