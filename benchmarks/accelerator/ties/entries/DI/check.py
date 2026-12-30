"""Small deterministic checks for ordering, identity and callback budgets."""

from collections import Counter
from candidate import rank


def verify(rows, same_key=False):
    order = sorted(rows, key=lambda r: (r["p"], r["p" if same_key else "s"]))
    for limit in (0, 1, 2, 3, 4, 5, 8, 12, 18, len(rows), None, 10**100):
        want = order[:limit]

        def counted(field):
            budget = Counter(map(id, rows))

            def key(row):
                assert limit != 0
                budget[id(row)] -= 1
                assert budget[id(row)] >= 0
                if field == "s":
                    assert row["p"] <= want[-1]["p"]
                return row[field]

            return key

        first = counted("p")
        second = first if same_key else counted("s")
        got = rank(rows, first, second, limit)
        assert type(got) is tuple and len(got) == len(want)
        assert all(a is b for a, b in zip(got, want))


verify(())
item = {"p": -1, "s": b"same", "payload": []}
verify((item,))
verify((item, item.copy(), item, item.copy(), item))

# Every combination of key types, including large integers and empty keys.
keys = ((-10**140, 0, 10**140), ("", "é", "春"), (b"", b"\0", b"\xff"))
for left in keys:
    for right in keys:
        verify(tuple({"p": a, "s": b, "payload": []}
                     for b in reversed(right) for a in left for _ in range(2)))

# A cutoff can fall in a large leading group or after earlier groups.
dense = tuple({"p": 0, "s": (7 * i) % 4, "payload": [i]} for i in range(67))
tail = tuple({"p": p, "s": 0} for p in range(35, 0, -1))
verify(dense + tail)
verify(tail + dense + ({"p": -2, "s": 0}, {"p": -1, "s": 0}))
verify(tail)
verify(tail + dense, same_key=True)
