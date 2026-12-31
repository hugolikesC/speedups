"""Check generated inputs and compare the query with direct booking arithmetic."""

import sys
from itertools import product
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


TEST = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge}
CALC = {"+": add, "-": sub, "*": mul}


def shape(expr, size, sources):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < size
        assert type(right) is int and 0 <= right < 4
        sources.add(left)
        return 1, 1, 1
    assert op in CALC
    a, b, c = shape(left, size, sources)
    d, e, f = shape(right, size, sources)
    return a + d + 1, max(b, e) + 1, c * f if op == "*" else c + f


def validate(data, n):
    assert type(data) is tuple and len(data) == 4
    tables, edges, group, expr = data
    assert type(tables) is tuple and 3 <= len(tables) <= 6
    for table in tables:
        assert type(table) is tuple and 0 < len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert all(type(k) is int and 0 <= k < 4 for k in (a, b))
        assert type(op) is str and (op in TEST or op == "*")
    ops = {edge[2] for edge in edges}
    assert ops & {"<", "<=", ">", ">=", "!="} and ops & {"==", "*"}
    sources = set()
    nodes, depth, terms = shape(expr, len(tables), sources)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and len(sources) >= 2

    windows, bids, cover = tables
    assert len(windows) == n and n <= len(bids) <= 2 * n
    assert len(cover) == (n + 3) // 4
    for i, (key, start, slots, power) in enumerate(windows):
        assert key == i and 1 <= slots <= 4 and start + 30 * slots in (480, 540)
        assert 300 <= power <= 900
    counts = [0] * n
    for key, courts, rate, setup in bids:
        assert 0 <= key < n and 1 <= courts <= 6 and 800 <= rate <= 1600
        assert 0 <= setup <= 750
        counts[key] += 1
    assert all(x in (1, 2) for x in counts)
    assert cover[0][0] == 360
    for ready, crew, wage, callout in cover:
        assert 360 <= ready <= 510 and ready % 15 == 0
        assert crew in (1, 2) and 1050 <= wage <= 1600 and 0 <= callout <= 1000


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return CALC[op](value(x, rows), value(y, rows))


def brute(tables, edges, group, expr):
    totals = {}
    for rows in product(*tables):
        if all(op == "*" or TEST[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + value(expr, rows)
    return tuple((k, *v) for k, v in sorted(totals.items()))


def booking_totals(tables, observed):
    windows, bids, cover = tables
    margins = {}
    for key, courts, rate, setup in bids:
        _, start, slots, power = windows[key]
        revenue = courts * slots * rate
        for ready, workers, wage, callout in cover:
            observed.add(("arrival", (ready > start) - (ready < start)))
            if ready > start:
                continue
            cost = setup + callout + slots * power + workers * slots * wage
            observed.add(("profit", revenue > cost))
            margins.setdefault(slots, []).append(revenue - cost)
    return tuple((k, len(v), sum(v)) for k, v in sorted(margins.items()))


def check():
    observed = set()
    for seed in (0, 1, 2, -15, 10**25):
        for n in (1, 2, 5, 11, 28):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            assert brute(*data) == booking_totals(data[0], observed)
    assert observed == {("arrival", d) for d in (-1, 0, 1)} | {
        ("profit", False), ("profit", True)
    }
    large = generate(23, 8192)
    validate(large, 8192)
    assert large == generate(23, 8192)


if __name__ == "__main__":
    check()
    print("All checks passed")
