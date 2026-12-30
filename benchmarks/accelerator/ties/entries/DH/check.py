from candidate import rank


def row(p, s):
    return {"first": p, "next": s, "payload": []}


def copies(items, target):
    return sum(item is target for item in items)


def verify(rows):
    ordered = sorted(rows, key=lambda r: (r["first"], r["next"]))
    for limit in (None, *range(len(rows) + 2), 10**100):
        first_calls, next_calls = [], []

        def primary(r):
            first_calls.append(r)
            return r["first"]

        def secondary(r):
            next_calls.append(r)
            return r["next"]

        got = rank(rows, primary, secondary, limit)
        want = ordered[:limit]
        assert type(got) is tuple and len(got) == len(want)
        assert all(a is b for a, b in zip(got, want))
        if limit == 0:
            assert not first_calls and not next_calls
        for r in rows:
            count = copies(rows, r)
            assert copies(first_calls, r) <= count
            tied = sum(x["first"] == r["first"] for x in rows) > 1
            reached = any(x["first"] == r["first"] for x in want)
            assert copies(next_calls, r) == (count if tied and reached else 0)


verify(())
verify((row(0, b""),))
a = row(0, b"x")
b = row(0, b"x")
verify((b, a, b, a, row(0, b"x")))
# The final row wins a primary tie that straddles the two-row cutoff.
verify((a, row(10**120, b"z"), b, row(-10**120, b""), a, row(0, b"")))
verify((row("β", 4), row("", 1), row("β", -7), row("", -2), row("中", 0)))
verify((row(b"\xff", "é"), row(b"\0", ""), row(b"\xff", "e\u0301")))
verify(tuple(row(i % 5, (i * 7) % 4) for i in range(17)))

calls = []


def shared(r):
    calls.append(r)
    return r["first"]


result = rank((a, b, a), shared, shared, 2)
assert len(result) == 2 and result[0] is a and result[1] is b
assert len(calls) == 3 and copies(calls, a) == 2 and copies(calls, b) == 1
