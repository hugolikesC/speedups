"""Validate the workload and reconcile small batches by unit disposition."""

import sys
from itertools import product
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(node, references):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        references.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a, references)
    nb, db, tb = inspect(b, references)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    fn = {"+": add, "-": sub, "*": mul}[op]
    return fn(evaluate(a, rows), evaluate(b, rows))


def by_disposition(shift, quote, terms):
    produced, rejected, fixed, overhead = shift
    driver, board, remainder, repair = quote
    price, reduction, fee, shipping = terms
    material = driver + driver + board + remainder
    full_margin = price - material - fee - shipping
    reduced_margin = full_margin - repair - reduction
    scrap_loss = material + repair
    return ((produced - rejected) * full_margin + fixed * reduced_margin
            - (rejected - fixed) * scrap_loss - overhead)


def check(seed, n):
    out = generate(seed, n)
    assert type(out) is tuple and len(out) == 2 and out == generate(seed, n)
    tables, expr = out
    assert type(tables) is tuple and len(tables) == 3
    for rows, length in zip(tables, (n, (n + 4) // 5, (n + 7) // 8)):
        assert type(rows) is tuple and len(rows) == length
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert all(0 <= fixed <= failed <= made and cost > 0
               for made, failed, fixed, cost in tables[0])
    assert all(min(row) > 0 for row in tables[1])
    assert all(price > cut + fee + freight for price, cut, fee, freight in tables[2])
    used = set()
    nodes, depth, terms = inspect(expr, used)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert used == set(product(range(3), range(4)))

    kit = (100, 300, 500, 50)
    sale = (2000, 400, 100, 50)
    assert evaluate(expr, ((10, 3, 2, 1000), kit, sale)) == 4700
    assert evaluate(expr, ((2, 2, 0, 1000), kit, sale)) == -3100
    if n <= 33:
        total = expected = 0
        for rows in product(*tables):
            value = evaluate(expr, rows)
            independently = by_disposition(*rows)
            assert type(value) is int and value == independently
            total += value
            expected += independently
        assert total == expected
    return tables


if __name__ == "__main__":
    for n in (1, 4, 5, 6, 8, 9, 17, 33):
        for seed in range(12):
            check(seed, n)
    shifts, quotes, contracts = check(91, 8192)
    assert any(price <= 4200 for price, *_ in contracts)
    assert any(price >= 4799 for price, *_ in contracts)
    assert any(0 < fixed < failed for _, failed, fixed, _ in shifts)
    print("All checks passed")
