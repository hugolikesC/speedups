"""Check the schema and both grouped ways of counting complete choices."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def validate(data, n):
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(k) is int for k in edge)
        parent, source, dest = edge
        assert 0 <= parent < child and 1 <= source <= 3 and 1 <= dest <= 3
    assert edges == ((0, 2, 1), (0, 2, 3), (2, 1, 2))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(k) is int and -(1 << 31) <= k < (1 << 31) for k in record)
            assert -2 <= record[0] <= 2
    return tables


def check_counts(tables, n):
    stock, prices, recipes, orders = tables
    assert len(orders) == n
    assert all(number == row[3] for number, row in enumerate(orders, 1))
    assert all(row[0] in (1, 2) for row in orders)
    assert all(row[0] in (1, 2) for row in recipes)
    assert len({(item, part) for _, item, _, part in recipes}) == len(recipes)
    assert len({(shop, part) for _, shop, part, _ in stock}) == len(stock)
    assert all((flag, units) == (0, 0) or (flag == 1 and units >= 4)
               for flag, _, _, units in stock)

    vendors = Counter(part for _, _, part, _ in stock)
    terms = Counter(part for _, part, _, _ in prices)
    bases = Counter(part for _, part, kind, _ in prices if kind == 0)
    assert vendors.keys() == terms.keys() == bases.keys()
    assert max(bases.values()) == 1
    assert max(vendors.values()) <= 5 and max(terms.values()) <= 2
    assert max(Counter(row[1] for row in recipes).values()) <= 4

    # One contribution per price term and vendor, even if stock is zero.
    per_item = Counter()
    for _, item, _, part in recipes:
        assert part in terms
        per_item[item] += vendors[part] * terms[part]
    demand = Counter(item for _, _, item, _ in orders)
    assert demand.keys() <= per_item.keys()
    count = sum(per_item[item] * frequency for item, frequency in demand.items())

    # Independently group requested recipe lines by component, then merchant.
    by_component = Counter()
    for _, item, _, part in recipes:
        by_component[part] += demand[item]
    by_merchant = Counter()
    for _, merchant, part, _ in stock:
        by_merchant[merchant] += by_component[part] * terms[part]
    assert sum(by_merchant.values()) == count
    assert n <= count <= 40 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000


def check():
    for n in (1, 2, 4, 5, 9, 10, 25, 1024, 8192):
        last = None
        for seed in (3, 41, 257, 6419):
            data = generate(seed, n)
            tables = validate(data, n)
            assert data == generate(seed, n)
            assert data != last
            last = data
            check_counts(tables, n)
    for bad in (0, -1, 8193, True):
        try:
            generate(3, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    check()
