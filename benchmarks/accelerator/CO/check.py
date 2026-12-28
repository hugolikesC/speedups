"""Check every placement against fresh scoring and a stable full ranking."""

import workload


def integer(value):
    return type(value) is int and abs(value) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    values = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 32
        assert all(c.isalnum() or c == "_" for c in name)
        assert name not in values and integer(value)
        kind, _, number = name.partition("_")
        assert number.isdigit() and number == str(int(number))
        assert 0 <= int(number) < (8 if kind == "share" else 32)
        if kind == "live":
            assert -1 <= value <= 50000
        elif kind == "base":
            assert 0 <= value <= 50000
        elif kind == "slots":
            assert 0 <= value <= 255
        else:
            assert kind == "share" and 0 <= value <= 100
        values[name] = value
    return values


def impressions(item, data):
    channel, half_hour = divmod(item, 8)
    if (data[f"slots_{channel}"] >> half_hour) % 2 == 0:
        return 0
    usual = data[f"base_{channel}"]
    now = data[f"live_{channel}"]
    if now == -1:
        now = usual
    if half_hour == 0:
        viewers = now
    elif half_hour == 1:
        viewers = (now + usual + 1) // 2
    else:
        viewers = usual
    whole, rest = divmod(viewers * data[f"share_{half_hour}"], 100)
    return whole + int(rest >= 50)


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    initial, frames = payload
    data = fields(initial)
    assert 1 <= len(initial) <= 128 and len(data) == 104
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert integer(k) and k == 8
    count = 0
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        edits = fields(changes)
        assert edits.keys() <= data.keys()
        data.update(edits)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= k <= min(256, len(items))
        count += len(items)
        priorities = []
        for item in items:
            assert integer(item) and 0 <= item <= 255
            value = workload.score(item, data.__getitem__)
            assert integer(value) and value == impressions(item, data)
            priority = workload.post(value)
            assert integer(priority) and priority == min(12, -(-value // 1000))
            priorities.append(priority)
        order = sorted(range(len(items)), key=priorities.__getitem__, reverse=True)
        expected.append(tuple(order[:k]))
    assert 1024 <= count <= 24000

    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 1 << 20
    for i, result in enumerate(actual):
        assert type(result) is tuple and len(result) == k
        assert all(integer(pos) for pos in result)
        assert result == expected[i], (i, result, expected[i])
    return actual, tuple(expected)


def example():
    data = {f"share_{s}": 100 for s in range(8)}
    for ch in range(32):
        data[f"slots_{ch}"] = 255
        data[f"live_{ch}"] = -1
        data[f"base_{ch}"] = 0
    data.update(base_0=1000, base_1=2001, base_2=1001, live_2=0, base_3=12001)
    group = (0, 1, 2, 8, 16, 17, 18, 0, 24, 25, 9, 26)
    changes = (("slots_3", 255), ("live_0", -1), ("live_2", 12001), ("share_0", 50))
    full = tuple(range(256))
    closed = tuple((f"slots_{i}", 0) for i in range(32))
    opened = tuple((f"slots_{i}", 255) for i in range(32))
    frames = (
        ((("live_0", 3000), ("slots_3", 254)), group),
        (changes, group),
        ((), full),
        ((("base_3", 5200), ("share_7", 0), ("slots_0", 0),
          ("live_31", 50000), ("share_0", 100)), full[::-1]),
        (closed[:31], full),
        (closed, full * 8),
        (opened, full),
        ((("base_31", 50000), ("share_7", 100)), (255,) * 8),
        ((("live_31", 50000),), full[::-1]),
    )
    actual, _ = verify((tuple(reversed(tuple(data.items()))), frames))
    assert actual[0] == (9, 11, 0, 3, 7, 10, 1, 6)
    assert actual[1] == (9, 11, 4, 5, 8, 10, 3, 6)
    assert actual[5] == actual[7] == tuple(range(8))


def repair_bound(frames):
    # Each initially empty or invalidated cell can be filled only once
    # before a further edit. Count even repeated or unused invalidations.
    widths = {"live": 2, "slots": 8, "base": 8, "share": 32}
    budget = 256
    for edits, _ in frames[1:]:
        if len(edits) >= 32:
            budget += 256
        else:
            budget += sum(widths[field.partition("_")[0]] for field, _ in edits)
    return min(budget, sum(len(set(ids)) for _, ids in frames))


def main():
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    previous = None
    saved = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed) and workload.label() == name
        for kind, payload in jobs.items():
            if previous is not None:
                assert previous[kind][0] != payload[0] and previous[kind][1] != payload[1]
            actual, expected = verify(payload)
            saved.append((actual, expected))
            frames = payload[1]
            items = sum(len(ids) for _, ids in frames)
            distinct = sum(len(set(ids)) for _, ids in frames)
            assert distinct < items and len(set(actual)) > 1
            print(seed, kind, "frames", len(frames), "placements", items,
                  "duplicates", items - distinct, "replacements",
                  sum(len(edits) for edits, _ in frames),
                  "band evaluation upper bound", repair_bound(frames))
        assert jobs == workload.cases(seed)
        previous = jobs
    example()
    assert all(actual == expected for actual, expected in saved)
    print("PASS")


if __name__ == "__main__":
    main()
