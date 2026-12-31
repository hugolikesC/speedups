"""Check the library workload and count joins by grouped frequencies."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert generate(seed, n) == result
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 4
    assert type(edges) is tuple and edges == ((0, 2, 1), (1, 2, 1), (2, 2, 2))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    assert type(group) is int and group == 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2

    holds, editions, copies, departures = tables
    assert len(copies) == n and len(holds) * 2 >= n
    assert len({serial for _, _, _, serial in copies}) == n
    assert len({ticket for _, ticket, _, _ in holds}) == len(holds)
    title = {e: w for _, w, e, _ in editions}
    assert len(title) == len(editions)
    assert set(title) == {e for _, e, _, _ in copies}
    assert len({(day, b) for _, day, b, _ in departures}) == len(departures)
    runs = Counter(b for _, _, b, _ in departures)
    assert all(1 <= trips <= 5 for trips in runs.values())
    assert all(b in runs for _, _, _, b in holds)
    assert all(b in runs for _, _, b, _ in copies)
    assert max(Counter(title[e] for _, e, _, _ in copies).values()) <= 24

    # Each copy links all holds on its work with all its branch departures.
    demand = Counter(w for _, _, w, _ in holds)
    assert demand.keys() <= set(title.values())
    count = sum(demand[title[e]] * runs[b] for _, e, b, _ in copies)

    # Regroup in the opposite direction, accumulating departures per work.
    options = Counter()
    for _, e, b, _ in copies:
        options[title[e]] += runs[b]
    assert count == sum(options[w] for _, _, w, _ in holds)
    assert len(holds) <= count <= 120 * len(holds) < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


if __name__ == "__main__":
    for size in (1, 25, 1024, 8192):
        totals = tuple(check(seed, size) for seed in (4, 29, 91, 174))
        if size > 1:
            assert len(set(totals)) > 1
    for seed in range(120):
        check(seed, 1 + seed % 32)
    print("OK")
