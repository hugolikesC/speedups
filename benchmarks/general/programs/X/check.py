"""Check typed payloads, full replies and every small comparison box."""

from itertools import product
from trial import _kernel, _Limit, cases, direct, label, optimized, strong


def valid(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for child in x:
            valid(child, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bytes, bool, type(None))


def compare(payload):
    valid(payload)
    saved = direct(payload)
    for f in (direct, strong, optimized):
        reply = f(payload)
        valid(reply)
        assert len(repr(reply)) < 1048576
        assert reply == saved
    return saved


def boxes(op, data):
    # Include ties, short-circuited tests and jumps across multiple boundaries.
    run = _kernel(op)
    points = tuple(product(range(9), repeat=2))
    oracle = compare((op, data, points))
    for (x, y), expected in zip(points, oracle):
        a, b = _Limit(x), _Limit(y)
        assert run(data, a, b) == expected
        assert a.low <= x < a.stop and b.low <= y < b.stop
        for (u, v), result in zip(points, oracle):
            if a.low <= u < a.stop and b.low <= v < b.stop:
                assert result == expected


def main():
    labels = label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    snapshots = []
    for seed in (1, 2):
        batch = cases(seed)
        assert tuple(batch) == ("first", "second", "third", "adverse")
        assert batch == cases(seed)
        for payload in batch.values():
            assert len(repr(payload)) < 1048576
            snapshots.append((payload, compare(payload)))
    for (p, _), (q, _) in zip(snapshots[:4], snapshots[4:]):
        assert p != q

    for op, data in (("pages", (3, ())), ("jobs", ()), ("pulses", ()),
                     ("pages", (3, (2, 7, 1, 3, 2, 6))),
                     ("pages", (2, (0, 2, 0, 0, 7, 0))),
                     ("jobs", ((3, 7), (4, 1), (2, 1), (5, 2))),
                     ("pulses", (0, 1, 5, 7, 4, 3, 4, 0, 8, 8, 2))):
        boxes(op, data)
        assert compare((op, data, ())) == ()
        big = (1 << 256) - 1
        compare((op, data, ((0, 0), (big, big), (big, 0), (0, big)) * 4))

    assert compare(("pages", (3, (8, 2, 1, 5)), ((3, 6),))) == (((1, 3), (4,)),)
    assert compare(("jobs", ((5, 4), (1, 3), (2, 1)), ((7, 5),))) == ((0, 2),)
    assert compare(("pulses", (4, 5, 7, 2, 5), ((2, 4),))) == ((1, 4),)
    ramp = tuple((k, k) for k in range(6)) + ((7, 7),) * 32
    compare(("jobs", ((1, 1),) * 9, ramp))
    for payload, old in reversed(snapshots):
        assert optimized(payload) == old
    print("ok")


if __name__ == "__main__":
    main()
