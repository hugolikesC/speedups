"""Deterministic identity, stability and callback checks."""
from collections import Counter

from candidate import rank


def row(a, b):
    return {"first": a, "second": b, "payload": []}


def check(rows, limits=(None, 0, 1, 2, 3, 5, 10**100)):
    expected = sorted(rows, key=lambda x: (x["first"], x["second"]))
    capacity = Counter(map(id, rows))
    for limit in limits:
        budget = {name: capacity.copy() for name in ("first", "second")}

        def key(name):
            def read(item):
                assert limit != 0
                budget[name][id(item)] -= 1
                assert budget[name][id(item)] >= 0
                return item[name]
            return read

        got = rank(rows, key("first"), key("second"), limit)
        want = expected[:limit]
        assert type(got) is tuple and len(got) == len(want)
        assert all(x is y for x, y in zip(got, want))


check(())
check((row(-1, b""),))
a, b = row("same", b"a"), row("same", b"a")
check((a, b, a, row("same", b"a"), b))
check((row(2**300, "z"), row(-2**400, "snow"), row(0, ""),
       row(0, "雪"), row(0, ""), row(-2**400, "snow")))
check((row(b"c", 0), row(b"", 7), row(b"c", -1), row(b"a", 4),
       row(b"c", -1), row(b"\x00", 9)), range(8))

# A late block wins inside an earlier primary tie, including a secondary tie.
middle = tuple(row("m", (769 - i) // 2) for i in range(770))
mixed = (row("z", 0),) + middle[:300] + (row("a", 1),) + middle[300:] + (row("a", 0),)
limits = (0, 1, 2, 3, 7, 64, 65, 192, 193, 194, 771, None, 10**100)
check(middle, limits)
check(mixed, limits)
check(tuple(row((i * 53) % 773, b"x") for i in range(773)), limits)
check(tuple(row(i % 37, str(i % 5)) for i in range(513)), limits)

# A single callback used for both keys needs only one pass.
seen = set()


def shared(item):
    assert id(item) not in seen
    seen.add(id(item))
    return item["second"]


best = rank(middle, shared, shared, 3)
assert len(best) == 3
assert all(x is y for x, y in zip(best, (middle[768], middle[769], middle[766])))
