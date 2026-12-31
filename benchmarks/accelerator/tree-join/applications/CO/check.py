"""Validate the ledger and count combinations without expanding the join."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert result == generate(seed, n)
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2

    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, start=1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 1), (1, 2, 3), (2, 1, 2), (0, 2, 2))

    orders, lines, editions, credits, postings = tables
    assert len(lines) == n
    titles = {eid: title for _, title, _, eid in editions}
    assert len(titles) == len(editions)
    credit_count = Counter(title for _, _, title, _ in credits)
    post_count = Counter(batch for _, _, batch, _ in postings)
    assert set(credit_count) == set(titles.values())
    assert set(post_count) == {batch for _, _, batch, _ in orders}
    assert 1 <= max(credit_count.values()) <= 4
    assert 1 <= max(post_count.values()) <= 3

    # Sum title multiplicities inside each order before including its batch.
    by_order = Counter()
    for _, order, eid, _ in lines:
        assert eid in titles
        by_order[order] += credit_count[titles[eid]]
    assert len(by_order) == len(orders)
    assert set(by_order) == {order for _, order, _, _ in orders}
    count = sum(by_order[order] * post_count[batch] for _, order, batch, _ in orders)
    assert n <= count <= 12 * n
    if n == 1024:
        assert 1_000 <= count <= 500_000
    if n == 8192:
        assert count < 4_000_000


def main():
    for n in (1, 2, 3, 7, 25, 1024, 8192):
        for seed in (0, 19, 203):
            check(seed, n)
    for n in (0, -1, 8193, True, 1.5):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError("Invalid n accepted")
    print("Ledger checks passed")


if __name__ == "__main__":
    main()
