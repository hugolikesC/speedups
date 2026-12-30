from collections import Counter
from itertools import product

from candidate import rank


def records(pairs):
    # Equal dictionaries can have different identities and cannot be ordered.
    return tuple({0: p, 1: s, 2: []} for p, s in pairs)


def check(rows, limit):
    want = tuple(sorted(rows, key=lambda r: (r[0], r[1]))[:limit])
    budget = [Counter(map(id, rows)) for _ in range(2)]

    def read(row, column):
        assert limit != 0
        budget[column][id(row)] -= 1
        assert budget[column][id(row)] >= 0
        return row[column]

    got = rank(rows, lambda r: read(r, 0), lambda r: read(r, 1), limit)
    assert type(got) is tuple and len(got) == len(want)
    assert all(a is b for a, b in zip(got, want))
    return len(rows) - sum(budget[1].values())


huge = 10**100
equal = records([(0, b"")] * 129)
shared = (equal[0], equal[1], equal[0], equal[2], equal[1]) * 5
unique = records((i, "unused") for i in range(31, -1, -1))
for limit in (None, 0, 1, 2, 7, 64, 65, 129, huge):
    for rows in ((), equal[:1], equal, shared):
        check(rows, limit)
    assert check(unique, limit) == 0

# An improving secondary key keeps replacing winners within one large tie.
boundary = records(("same", i // 3) for i in range(512, -1, -1))
for limit in (1, 2, 17, 256, 257, huge):
    assert check(boundary, limit) == len(boundary)

# Interleave better and worse primary groups as the cutoff moves.
domains = ((-huge, 0, huge), ("", "é", "雪" * 80), (b"", b"\0", b"\xff" * 60))
for p, s in product(domains, repeat=2):
    rows = records((p[(i * 7 // 5) % 3], s[(i * 5 // 3) % 3]) for i in range(43))
    for limit in (0, 1, 2, 3, 8, 15, 27, 43, huge, None):
        check(rows, limit)

for pairs in product(((1, 1), (1, 0), (0, 1)), repeat=6):
    rows = records(pairs)
    for limit in (1, 2, 3):
        check(rows, limit)
