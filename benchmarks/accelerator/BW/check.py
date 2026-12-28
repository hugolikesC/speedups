"""Check all allocation decisions against fresh scoring and a stable full sort."""

from string import ascii_letters, digits

from workload import cases, k, label, post, score, special


_FIELDS = frozenset(f"{tag}_{n}" for tag, count in (
    ("days", 8), ("factor", 6), ("rate", 48), ("stock", 48)) for n in range(count))


def _integer(value):
    assert type(value) is int and -(1 << 63) < value < (1 << 63)


def _pairs(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and 1 <= len(field) <= 32
        assert all(c in ascii_letters + digits + "_" for c in field)
        assert field in _FIELDS and field not in names
        names.add(field)
        _integer(value)
        assert value >= 0
    return names


def _formula(values, item):
    # Independently count the quarter boundaries strictly below the deficit.
    shop, product = divmod(item, 6)
    scaled = values[f"rate_{item}"] * values[f"days_{shop}"] * values[f"factor_{product}"]
    need = -(-scaled // 100)
    if need == 0:
        return 0, 0
    short = max(0, need - values[f"stock_{item}"])
    return -(-10000 * short // need), sum(4 * short > q * need for q in range(4))


def _check(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert 1 <= len(initial) <= 128 and _pairs(initial) == _FIELDS
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    values = dict(initial)
    expected = []
    total = tied = edits = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        _pairs(changes)
        edits += len(changes)
        values.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert type(k()) is int and 1 <= k() <= min(256, len(items))
        total += len(items)
        bands = []
        for item in items:
            _integer(item)
            assert 0 <= item < 48
            raw = score(item, values.__getitem__)
            tier = post(raw)
            _integer(raw)
            _integer(tier)
            assert (raw, tier) == _formula(values, item)
            bands.append(tier)
        order = sorted(range(len(bands)), key=bands.__getitem__, reverse=True)
        expected.append(tuple(order[:k()]))
        tied += bands[order[k() - 1]] == bands[order[k()]]
    assert 1024 <= total <= 24_000

    actual = special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 1 << 20
    for step, (got, wanted) in enumerate(zip(actual, expected)):
        assert type(got) is tuple and len(got) == k()
        assert all(type(i) is int and 0 <= i < len(frames[step][1]) for i in got)
        assert got == wanted, (step, got, wanted)
    assert actual == tuple(expected)
    return actual, (total, edits, tied)


def _hand_check():
    # Seven lines and one covered line repeated at the end of the manifest.
    fields = tuple((name, 1 if name.startswith("days_") else 100)
                   for name in sorted(_FIELDS, reverse=True))
    head = (0, 1, 2, 3, 1, 4, 5, 6)
    items = head + (7,) * 120
    updates = tuple((f"stock_{j}", value)
                    for j, value in enumerate((75, 74, 50, 49, 25, 24, 99)))
    frames = (
        (updates, items),
        ((("stock_6", 70),), items),
        ((("stock_0", 74),), items),
        ((("stock_1", 80),), items),
        ((("days_0", 0),), items),
        ((("stock_1", 0), ("rate_0", 0)), items),
        ((("days_0", 1), ("factor_0", 0)), items),
        ((), head[::-1] + (7,) * 120),
    )
    got, _ = _check((fields, frames))
    assert got == (
        (6, 3, 5, 1, 2, 4), (6, 3, 5, 1, 2, 4),
        (6, 3, 5, 0, 1, 2), (6, 3, 5, 0, 2, 7),
        (7, 0, 1, 2, 3, 4), (7, 0, 1, 2, 3, 4),
        (1, 4, 6, 3, 5, 2), (1, 3, 6, 2, 4, 5))

    for size in (8, 2048):
        all_one = (47,) * size
        same = ((), all_one)
        repeated = (same,) * 7 + (((("stock_47", 0),), (47,) * 1024),)
        replies, _ = _check((fields, repeated))
        assert replies == (tuple(range(6)),) * 8

    # Exercise both sides of each band boundary. Code 47 is absent until
    # the order changes. Code 6 occurs only after the initial cutoff.
    fixed = (0, 1, 2, 3, 4, 5, 6, 0, 6) + (9,) * 23
    transitions = [(tuple((f"stock_{j}", 50) for j in range(6)), fixed)]
    for line in (6, 0, 47):
        for stock in (75, 74, 50, 49, 25, 24, 26, 51, 76, 0):
            transitions.append((((f"stock_{line}", stock),), fixed))
    transitions.append(((), (47,) + fixed))
    _check((fields, tuple(transitions)))


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert all(c in ascii_letters + digits + " -" for c in name)
    assert k() == 6
    previous = {}
    retained = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed) and jobs["ordinary"] != jobs["adverse"]
        for kind, payload in jobs.items():
            assert label() == name and k() == 6
            if kind in previous:
                assert all(a != b for a, b in zip(previous[kind], payload))
            previous[kind] = payload
            replies, counts = _check(payload)
            changes = sum(x != y for x, y in zip(replies, replies[1:]))
            assert changes and counts[2]
            retained.append((payload, replies))
            print(seed, kind, "items, edits, ties at cutoff", counts, "changed lists", changes)
    _hand_check()
    for job, replies in retained:
        assert special(job) == replies
    print("PASS")


if __name__ == "__main__":
    main()
