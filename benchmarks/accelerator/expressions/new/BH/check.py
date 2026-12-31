"""Compare tiny queries with individual current and historical accounts."""

from itertools import product
from operator import eq, lt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def evaluate(expr, pick):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pick[a][b]
    x = evaluate(a, pick)
    y = evaluate(b, pick)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def query(tables, edges, group, expr):
    assert len(tables[0]) <= 49
    operators = {"<": lt, "==": eq}
    result = {}
    for pick in product(*tables):
        if all(operators[op](pick[p][a], pick[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = pick[0][group]
            count, total = result.get(key, (0, 0))
            result[key] = count + 1, total + evaluate(expr, pick)
    return result


def accounts(tables):
    current, historical, prices = tables
    rates = {week: (sale, bag, power) for week, sale, bag, power in prices}
    result = {}
    for line, week, grams, wh in current:
        sale, bag, power = rates[week]
        earned = grams * sale - grams * bag - wh * power
        for _, old_grams, old_wh, _ in historical:
            if old_grams <= grams:
                continue
            reference = old_grams * sale - old_grams * bag - old_wh * power
            count, total = result.get(line, (0, 0))
            result[line] = count + 1, total + reference - earned
    return result


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 1) // 2, (n + 23) // 24)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    batches, historical, prices = tables
    assert len({row[0] for row in prices}) == len(prices)
    assert {row[1] for row in batches} == {row[0] for row in prices}
    assert all(0 < grams < 10000 and wh > 0 for _, _, grams, wh in batches)
    assert all(0 < grams < 10000 and wh > 0 for _, grams, wh, _ in historical)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("<", "==")
    assert {edge[2] for edge in edges} == {"<", "=="}
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 6
    if n <= 49:
        assert query(*result) == accounts(tables)
    return edges, group, expr


def main():
    for seed in (1, 2, 17, 53):
        for n in (1, 4, 25, 49):
            check(seed, n)
    schema = check(31, 8192)
    tables = (
        ((2, 0, 8500, 3000), (2, 0, 8500, 3000), (4, 1, 8505, 3200),
         (1, 1, 8510, 3810), (9, 0, 8505, 3750)),
        ((0, 8500, 3001, 115), (1, 8505, 3500, 110), (2, 8510, 4000, 108)),
        ((0, 1200, 200, 20), (1, 2200, 200, 10)),
    )
    expected = {2: (4, -30000), 4: (1, 2000), 9: (1, 0)}
    assert query(tables, *schema) == accounts(tables) == expected
    print("All checks passed")


if __name__ == "__main__":
    main()
