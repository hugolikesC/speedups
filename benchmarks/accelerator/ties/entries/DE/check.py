from collections import Counter
from itertools import permutations

from candidate import rank


def check(rows, same_key=False):
    counts = Counter(map(id, rows))
    for limit in (None, 0, 1, 2, 3, 4, len(rows), 10**100):
        p_calls = Counter()
        s_calls = Counter()

        def primary(row):
            p_calls[id(row)] += 1
            return row["p"]

        def secondary(row):
            s_calls[id(row)] += 1
            return row["s"]

        field = "p" if same_key else "s"
        ordered = sorted(rows, key=lambda row: (row["p"], row[field]))
        want = ordered[:limit]
        got = rank(rows, primary, primary if same_key else secondary, limit)
        assert type(got) is tuple and len(got) == len(want)
        assert all(a is b for a, b in zip(got, want))
        assert p_calls <= counts and s_calls <= counts
        if limit == 0:
            assert not p_calls and not s_calls
        if not same_key:
            # Only tie groups represented in the result need secondary keys.
            groups = Counter(row["p"] for row in rows)
            used = {row["p"] for row in want}
            assert s_calls == Counter(
                id(row) for row in rows if row["p"] in used and groups[row["p"]] > 1
            )


def record(p, s):
    return {"p": p, "s": s, "payload": []}


check(())
a = record(0, "β")
b = record(0, "β")
assert a == b and a is not b
check((a,))
check((a, b, a, b, b))
check((a, record(0, "a"), b, a))
check((a, b, record(-1, "x"), a), same_key=True)
for rows in permutations((a, b, record(0, ""), record(-2**90, "z"), record(2**90, "a"))):
    check(rows)
check(tuple(record(p, s) for p, s in (
    (b"z", 2), (b"a", 4), (b"z", 0), (b"a", -5), (b"b", 1), (b"z", -8)
)))
check(tuple(record(p, s) for p, s in (
    ("λ", b"z"), ("", b"a"), ("λ", b"\x00"), ("x", b"x"), ("λ", b"")
)))
check(tuple(record(p, b"") for p in range(9, -1, -1)))
