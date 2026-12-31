"""Check bounds and compare tiny query results with physical volume accounting."""

import sys
from itertools import product
from operator import eq, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def size(node, used):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < 3 and 0 <= y < 4
        used.add(x)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, b, c = size(x, used)
    d, e, f = size(y, used)
    return 1 + a + d, 1 + max(b, e), c * f if op == "*" else c + f


def value(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = value(x, rows), value(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def exhaust(tables, edges, group, expr):
    assert all(len(t) <= 17 for t in tables)
    compare = {"<=": le, "==": eq}
    margins = {}
    for rows in product(*tables):
        if all(compare[op](rows[p][a], rows[i][b]) for i, (p, a, op, b) in enumerate(edges, 1)):
            margins.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((home, len(xs), sum(xs)) for home, xs in sorted(margins.items()))


def direct(tables):
    surveys, lots, tests = tables
    yield_samples = {}
    for batch, _, loose, loss in tests:
        yield_samples.setdefault(batch, []).append(loose - loss)
    output = []
    for home, area, gap, _ in surveys:
        litres = sum(gap for _ in range(area))
        count = total = 0
        for _, batch, bags, advertised in lots:
            if advertised < litres:
                continue
            for settled in yield_samples[batch]:
                balance = -litres
                for _ in range(bags):
                    balance += settled
                total += balance
                count += 1
        if count:
            output.append((home, count, total))
    return tuple(sorted(output))


def check(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is tuple and len(data) == 4
    tables, edges, group, expr = data
    assert type(group) is int and group == 0
    assert type(edges) is tuple and edges == ((0, 3, "<=", 3), (1, 1, "==", 0))
    for edge in edges:
        assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, n, ((n + 7) // 8) * min(n, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    used = set()
    nodes, depth, terms = size(expr, used)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and used == {0, 1, 2}
    homes, lots, tests = tables
    assert len({home for home, *_ in homes}) == n
    assert all(area * gap == required > 0 for _, area, gap, required in homes)
    ratings = {}
    for _, batch, bags, litres in lots:
        assert bags > 0 and litres % bags == 0
        assert ratings.setdefault(batch, litres // bags) == litres // bags
    assert {(b, j) for b, j, _, _ in tests} == {
        (b, j) for b in ratings for j in range(min(n, 3))}
    assert all(0 < loss < volume for _, _, volume, loss in tests)
    if n <= 17:
        assert exhaust(*data) == direct(tables)
    return edges, group, expr


if __name__ == "__main__":
    for seed in (0, 1, -17, 151):
        for n in (1, 2, 5, 8, 9, 17):
            check(seed, n)
    schema = check(37, 8192)
    # Exact advertised coverage admits the second home. Its two signed
    # differences cancel. No lot qualifies for the final home.
    hand = (((101, 55, 20, 1100), (102, 50, 30, 1500), (103, 100, 30, 3000)),
            ((10, 4, 5, 1500), (11, 5, 4, 1200)),
            ((4, 0, 330, 40), (4, 1, 350, 40), (5, 0, 325, 30)))
    assert direct(hand) == exhaust(hand, *schema) == ((101, 3, 880), (102, 2, 0))
