"""Validate the generator and count index entries using only group sizes."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_shape(case, n):
    assert type(case) is tuple and len(case) == 3
    tables, edges, group = case
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 1
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert edges == ((0, 2, 1), (1, 3, 1), (2, 2, 3), (2, 1, 2))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
        assert {row[a] for row in tables[parent]} == {row[b] for row in tables[child]}


def check_counts(tables, n):
    catalog, links, meanings, forms, quotes = tables
    assert len({r[2] for r in catalog}) == len(catalog)
    assert len({r[1] for r in meanings}) == len(meanings)
    assert len({(r[1], r[3]) for r in links}) == len(links)
    assert len({(r[2], r[3]) for r in forms}) == len(forms)
    assert len(quotes) == len({r[3] for r in quotes}) == n

    citations = Counter(q[2] for q in quotes)
    evidence = Counter()
    for strength, _, frequency, sense in links:
        assert frequency > 0 and strength == min(2, frequency)
        evidence[sense] += frequency
    assert evidence == citations

    # Each domain and each sense has one catalog or dictionary row.
    # The remaining choices are independent after fixing the sense.
    topics = Counter(link[3] for link in links)
    variants = Counter(form[3] for form in forms)
    assert all(1 <= m <= 3 for m in topics.values())
    assert all(1 <= m <= 3 for m in variants.values())
    count = sum(
        topics[sense] * variants[word] * citations[sense]
        for _, sense, word, _ in meanings
    )
    assert n <= count <= 9 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000


def main():
    for n in (1, 25, 1024, 8192):
        for seed in (1, 2, 43, 6701):
            case = generate(seed, n)
            assert case == generate(seed, n)
            check_shape(case, n)
            check_counts(case[0], n)
    for invalid in (-1, 0, 8193, False, 1.0):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid n accepted")
    print("Checks passed")


if __name__ == "__main__":
    main()
