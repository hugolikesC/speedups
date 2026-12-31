"""Check input contracts and count allocations without expanding the join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_inventory(lots, slots, limit):
    owner = {serial: key for _, _, key, serial in lots}
    assert len(owner) == len(lots)
    assert max(Counter(owner.values()).values()) <= limit
    bookings = Counter(serial for _, serial, _, _ in slots)
    assert max(bookings.values()) <= 3
    assert len({row[1:] for row in slots}) == len(slots)
    per_key = Counter()
    for serial, key in owner.items():
        per_key[key] += bookings[serial]
    assert all(1 <= c <= limit * 3 for c in per_key.values())
    # Tally once more by assigning each slot directly to its inventory group.
    assert per_key == Counter(owner[s] for _, s, _, _ in slots)
    return per_key


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert generate(seed, n) == result
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 3
    assert type(edges) is tuple and edges == ((0, 1, 2), (1, 3, 1), (0, 2, 2), (3, 3, 1))
    for edge in edges:
        assert type(edge) is tuple and all(type(i) is int for i in edge)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2

    orders, seeds, treatments, trays, washes = tables
    assert len(orders) == n
    seed_choices = check_inventory(seeds, treatments, 4)
    tray_choices = check_inventory(trays, washes, 6)
    formats = min(4, len(seed_choices))
    for _, variety, pool, bay in orders:
        assert pool == bay * formats + variety % formats
        assert seed_choices[variety] and tray_choices[pool]

    frequencies = Counter((v, p) for _, v, p, _ in orders)
    total = sum(f * seed_choices[v] * tray_choices[p] for (v, p), f in frequencies.items())
    assert n <= total <= n * 216 and total < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000
    return total


if __name__ == "__main__":
    for size in (1, 25, 1024, 8192):
        counts = tuple(check(seed, size) for seed in (1, 7, 42, 106))
        print(size, counts)
    for seed in range(120):
        check(seed, 1 + seed % 31)
    print("OK")
