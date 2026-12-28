"""Validate the dispatch contract and compare every position with a fresh sort."""

from collections import Counter
from string import ascii_letters, digits

import workload


ROLES = ("clean", "wash", "hand", "pump", "plug", "drive")


def integer(n):
    assert type(n) is int and abs(n) < 2**63


def record(t, length):
    assert type(t) is tuple and len(t) == length


def small(obj):
    data = repr(obj)
    assert data.isascii() and len(data) <= 2**20
    return data


def fields(pairs):
    assert type(pairs) is tuple and len(pairs) <= 128
    mapping = {}
    for pair in pairs:
        record(pair, 2)
        name, value = pair
        assert type(name) is str and 1 <= len(name) <= 32
        assert all(c in ascii_letters + digits + "_" for c in name)
        assert name not in mapping
        integer(value)
        role = name.split("_")[0]
        assert (-1 if role == "wash" else 0) <= value <= (60 if role == "drive" else 1439)
        mapping[name] = value
    return mapping


def direct(payload):
    record(payload, 2)
    initial, frames = payload
    state = fields(initial)
    sites = len(state) // 6
    assert 1 <= sites <= 21
    assert state.keys() == {f"{role}_{i}" for i in range(sites) for role in ROLES}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    total = 0
    for frame in frames:
        record(frame, 2)
        changes, items = frame
        updates = fields(changes)
        assert updates.keys() <= state.keys()
        state.update(updates)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= workload.k() <= min(256, len(items))
        total += len(items)
        bands = []
        for item in items:
            integer(item)
            assert 0 <= item < sites * 12 * 288
            raw = workload.score(item, state.__getitem__)
            integer(raw)
            grade = workload.post(raw)
            integer(grade)
            assert grade == max(0, min(14, -(-(raw + 10) // 5)))
            bands.append(grade)
        order = sorted(range(len(items)), key=lambda pos: (-bands[pos], pos))
        expected.append(tuple(order[:workload.k()]))
    assert 1024 <= total <= 24000
    return tuple(expected)


def compare(payload):
    before = small(payload)
    expected = direct(payload)
    actual = workload.special(payload)
    record(actual, len(payload[1]))
    for i, (positions, (_, items)) in enumerate(zip(actual, payload[1])):
        record(positions, workload.k())
        for pos in positions:
            integer(pos)
            assert 0 <= pos < len(items)
        assert len(set(positions)) == workload.k()
        assert positions == expected[i], (i, positions, expected[i])
    small(actual)
    assert small(payload) == before
    return actual


def example():
    # One depot, a 01:10 handoff for all plans, a repeat and an earlier wash.
    initial = (("pump_0", 75), ("hand_0", 85), ("drive_0", 4),
               ("wash_0", -1), ("clean_0", 60), ("plug_0", 80))
    tickets = tuple(288 * p + 14 for p in range(12)) + (2894, 589)
    items = tickets + (287,) * 114
    reopen = (("wash_0", 70),)
    frames = ((reopen, items), ((("wash_0", -1),), items),
              ((("hand_0", 90),), items[::-1]), (reopen, items),
              ((("hand_0", 999),), items), ((("drive_0", 3),), items),
              ((), (0,) * 128), ((), (287,) * 128))
    answer = compare((initial, frames))
    state = dict(initial)
    for changes, raw in zip((reopen, (("wash_0", -1),)), (
        (0, 8, 9, 13, 13, 13, 13, 17, 32, 32, 32, 32, 32, 14),
        (0, 8, 31, 31, 13, 13, 35, 35, 32, 32, 49, 49, 49, 36),
    )):
        state.update(changes)
        assert tuple(workload.score(t, state.__getitem__) for t in tickets) == raw
    assert answer[0] == answer[3] == answer[4] == (8, 9, 10, 11, 12, 7, 3, 4, 5, 6, 13, 1)
    assert answer[1] == (10, 11, 12, 13, 2, 3, 6, 7, 8, 9, 4, 5)
    assert answer[6] == answer[7] == tuple(range(12))
    return (initial, frames), answer


def extremes():
    # Reverse the field order. Include a fully saturated depot and both slot ends.
    initial = tuple((f"{name}_{d}", 0) for d in range(20, -1, -1) for name in ROLES[::-1])
    changes = (("clean_20", 1439), ("drive_20", 60), ("wash_20", -1))
    ends = tuple(p * 288 + slot for p in range(21 * 12) for slot in (287, 0))
    last = 21 * 12 * 288 - 1
    frames = ((changes, (last, 287) * 6), (changes, ends),
              ((), ends[::-1]), ((), (287,) * 2036 + (last,) * 12),
              ((("drive_20", 0), ("clean_20", 0)), ends), ((), ends),
              ((("wash_20", 1439),), ends), ((("wash_20", 0),), ends))
    answers = compare((initial, frames))
    assert answers[0] == tuple(range(0, 12, 2)) + tuple(range(1, 12, 2))
    assert answers[3] == tuple(range(2036, 2048))


def main():
    name = workload.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert all(c in ascii_letters + digits + " -" for c in name)
    integer(workload.k())
    assert workload.k() == 12
    first, saved = example()
    extremes()
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert all(type(key) is str for key in cases)
        assert cases == workload.cases(seed)
        for tag, payload in cases.items():
            if previous is not None:
                assert previous[tag] != payload
            compare(payload)
            counts = Counter(item for _, items in payload[1] for item in items)
            print(seed, tag, "items", sum(counts.values()), "codes", len(counts),
                  "profiles", len({i // 288 for i in counts}),
                  "top 20 occurrences", sum(c for _, c in counts.most_common(20)))
        previous = cases
    assert workload.special(first) == saved
    print("PASS four generated streams, hand example, boundary case and replay")


if __name__ == "__main__":
    main()
