"""Validate the generated streams, fresh evaluation and the quantity tables."""

import re
from itertools import product

import workload


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def pairs(entries):
    assert type(entries) is tuple
    fields = {}
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in fields
        integer(value)
        kind, number = key.split("_")
        assert kind in ("desk", "free", "back", "wait")
        assert 0 <= int(number) < (8 if kind == "desk" else 32)
        assert value >= (-1 if kind == "desk" else 0)
        fields[key] = value
    return fields


def by_slot(item, state):
    """Try each appointment directly at its pickup time."""
    pool, offset = divmod(item, 8)
    opening = state[f"desk_{pool // 4}"]
    stock = state[f"free_{pool}"]
    batch = state[f"back_{pool}"]
    arrival = state[f"wait_{pool}"]
    for number, minute in enumerate(range(0, 121, 15), start=1):
        if 0 <= opening <= minute:
            supply = stock + (batch if arrival <= minute else 0)
            if supply >= offset + 1:
                return number
    return 0


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    saved = repr(payload)
    assert saved.isascii() and len(saved) <= 2**20
    initial, frames = payload
    state = pairs(initial)
    assert 1 <= len(state) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = edits = queue_changes = 0
    expected = []
    previous = None
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        changed = pairs(changes)
        assert all(key in state for key in changed)
        state.update(changed)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        edits += len(changes)
        if previous is not None and items != previous:
            queue_changes += 1
        previous = items

        row = []
        for item in items:
            integer(item)
            assert 0 <= item < 256
            score = workload.score(item, state.__getitem__)
            integer(score)
            answer = workload.post(score)
            integer(answer)
            assert answer == by_slot(item, state), (item, score, answer)
            row.append(answer)
        expected.append(tuple(row))
    assert 1024 <= total <= 24000

    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    for index, (row, wanted) in enumerate(zip(actual, expected)):
        assert type(row) is tuple and len(row) == len(wanted)
        for code in row:
            integer(code)
        assert row == wanted, (index, row, wanted)
    assert repr(actual).isascii() and len(repr(actual)) <= 2**20
    assert repr(payload) == saved
    return actual, (total, edits, queue_changes)


def hand():
    # One desk, four pools. Repeat a small group to include duplicate tickets.
    initial = (
        ("free_0", 2), ("back_0", 2), ("wait_0", 31),
        ("free_1", 8), ("back_1", 0), ("wait_1", 0),
        ("free_2", 0), ("back_2", 8), ("wait_2", 121),
        ("free_3", 0), ("back_3", 0), ("wait_3", 15), ("desk_0", 0),
    )
    a = (0, 1, 2, 3, 4, 2, 15, 23)
    b = a[::-1]
    frames = (
        ((("desk_0", 5),), a),
        ((("free_0", 0), ("back_0", 4), ("wait_0", 15)), a),
        ((("desk_0", -1), ("wait_2", 120)), a),
        ((("free_0", 8), ("wait_0", 123), ("free_2", 1)), b),
        ((("desk_0", 0),), b),
        ((("desk_0", 121),), b),
        ((("desk_0", 1), ("free_0", 3), ("back_0", 1), ("wait_0", 16)), b),
        ((("wait_0", 30), ("free_1", 10)), a),
    )
    wanted = (
        (2, 2, 4, 4, 0, 4, 2, 0),
        (2, 2, 2, 2, 0, 2, 2, 0),
        (0,) * 8,
        (0,) * 8,
        (9, 1, 1, 1, 1, 1, 1, 1),
        (0,) * 8,
        (9, 2, 2, 0, 3, 2, 2, 2),
        (2, 2, 2, 3, 0, 2, 2, 9),
    )
    payload = initial, tuple((edits, items * 16) for edits, items in frames)
    actual, _ = verify(payload)
    assert actual == tuple(row * 16 for row in wanted)
    state = dict(initial)
    state.update(frames[0][0])
    assert tuple(workload.score(i, state.__getitem__) for i in a) == (5, 5, 31, 31, -1, 31, 5, 121)


def boundaries():
    # Exercise all byte keys, reversed field order, identical replacements,
    # closed desks, saturation and both sides of the two-hour limit.
    delays = (-1, 0, 1, 14, 15, 16, 119, 120, 121)
    counts = (0, 1, 2, 4, 7, 8, 9, 12)

    def fields(t):
        result = []
        for p in range(32):
            result.append((f"back_{p}", counts[(p // 4 + t) % 8]))
            result.append((f"wait_{p}", delays[1 + (p + 3 * t) % 8]))
            result.append((f"free_{p}", counts[(p + t) % 8]))
        for d in range(8):
            result.append((f"desk_{d}", delays[(d + t) % 9]))
        return tuple(reversed(result))

    items = tuple(range(256))
    frames = tuple((fields(t), items[t:] + items[:t]) for t in range(18))
    verify((fields(0), frames))


def projected_classes():
    # Each count clips to 0..8. Both time fields have ten possible codes.
    # Test one input for every combination, including all eight quantities.
    grid = tuple(range(0, 121, 15))
    for value in range(-1, 122):
        wanted = next((i for i, minute in enumerate(grid, 1) if 0 <= value <= minute), 0)
        assert workload.post(value) == wanted
    profiles = tuple(product(range(9), range(9), grid + (121,)))
    columns = ("free", "back", "wait")
    empty = tuple((f"{kind}_{i}", 0) for i in range(32) for kind in columns)
    checked = 0
    for opening in (-1,) + grid:
        initial = tuple((f"desk_{i}", opening) for i in range(8)) + empty
        frames = []
        for first in range(0, len(profiles), 32):
            batch = profiles[first:first + 32]
            edits = tuple((f"{kind}_{i}", value)
                          for i, profile in enumerate(batch)
                          for kind, value in zip(columns, profile))
            frames.append((edits, tuple(range(8 * len(batch)))))
        _, stats = verify((initial, tuple(frames)))
        checked += stats[0]
    assert checked == 64800


def main():
    title = workload.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    hand()
    boundaries()
    projected_classes()
    previous = None
    saved = []
    print("seed stream     requests  edits  queue changes")
    for seed in (1, 2):
        samples = workload.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == workload.cases(seed)
        assert samples["ordinary"] != samples["adverse"]
        for name, payload in samples.items():
            if previous is not None:
                assert previous[name] != payload
            answer, stats = verify(payload)
            saved.append((payload, answer))
            print(f"{seed:4} {name:9} {stats[0]:8} {stats[1]:6} {stats[2]:14}")
        previous = samples
    for payload, saved_answer in reversed(saved):
        assert workload.special(payload) == saved_answer
    print("All direct, slot enumeration and specialist replies agree.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
