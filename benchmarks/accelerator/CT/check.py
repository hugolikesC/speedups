"""Bound checks, chronological replay and independent trip calculations."""

import re

import workload


GROUPS = ("easy", "tour", "fast")


def integer(value):
    return type(value) is int and abs(value) < 2**63


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    fields = {p + str(i) for p in ("leg_", "wait_") for i in range(24)}
    fields.update(p + g for p in ("pace_", "min_", "pause_") for g in GROUPS)

    def check_fields(pairs):
        assert type(pairs) is tuple
        seen = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            field, value = pair
            assert type(field) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", field)
            assert field in fields and field not in seen and integer(value)
            assert value >= (-1 if field.startswith("wait_") else 0)
            if field.startswith(("pace_", "leg_")):
                assert value > 0
            seen.add(field)
        return seen

    assert check_fields(initial) == fields
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        check_fields(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(i) and 0 <= i < 1728 for i in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 2**20


def independent(item, data):
    group = GROUPS[item // 576]
    here = (item // 24) % 24
    length = item % 24 + 1
    travel = 0
    possible = []
    for completed in range(1, length + 1):
        travel += data[f"leg_{here}"]
        here = (here + 1) % 24
        if completed * 2 >= length and completed < length:
            wait = data[f"wait_{here}"]
            if wait != -1:
                possible.append(wait)
    whole, extra = divmod(travel * data["pace_" + group], 100)
    duration = whole + (extra > 0)
    limit = data["min_" + group]
    if 0 < limit <= duration and possible:
        duration += possible[0] + data["pause_" + group]
    slots, part = divmod(duration, 300)
    return duration, 5 * (slots + (part > 0))


def replies(expected, got):
    assert type(got) is tuple and len(got) == len(expected)
    for j, (frame, target) in enumerate(zip(got, expected)):
        assert type(frame) is tuple and len(frame) == len(target)
        for i, (value, want) in enumerate(zip(frame, target)):
            assert integer(value) and value == want, (j, i, value, want)


def verify(payload):
    validate(payload)
    initial, frames = payload
    data = dict(initial)
    direct = []
    for changes, items in frames:
        data.update(changes)
        frame = []
        for item in items:
            raw = workload.score(item, data.__getitem__)
            value = workload.post(raw)
            assert integer(raw) and integer(value)
            assert independent(item, data) == (raw, value), (item, raw, value)
            frame.append(value)
        direct.append(tuple(frame))
    direct = tuple(direct)
    got = workload.special(payload)
    replies(direct, got)
    assert len(repr(got).encode("ascii")) <= 2**20
    return direct, got


def hand():
    fields = [(f"leg_{i}", 60) for i in range(24)]
    fields += [(f"wait_{i}", (0, 120, 30)[i] if i < 3 else -1) for i in range(24)]
    for g, p, m, r in (("easy", 100, 180, 120), ("tour", 125, 300, 60),
                       ("fast", 80, 0, 0)):
        fields.extend((("pace_" + g, p), ("min_" + g, m), ("pause_" + g, r)))

    # The first route starts at 22, takes four legs and can pause at 0
    # or 1, never 2. It is repeated at the last position.
    items = (531, 555, 1, 1107, 1711, 26, 23, 531)
    changes = (
        (),
        (("wait_0", 240),),
        (("wait_0", 241),),
        (("wait_0", -1), ("wait_1", 300)),
        (("wait_1", -1),),
        (("leg_23", 61),),
        (("min_easy", 0), ("wait_2", 720)),
        (("leg_23", 60), ("wait_0", 0), ("wait_1", 120), ("min_easy", 180), ("wait_2", 30)),
    )
    expected = (
        (10, 10, 5, 10, 10, 5, 25, 10),
        (10, 10, 5, 10, 10, 5, 25, 10),
        (15, 10, 5, 15, 10, 5, 25, 15),
        (15, 15, 5, 15, 10, 5, 25, 15),
        (5, 10, 5, 5, 10, 5, 25, 5),
        (5, 10, 5, 10, 10, 5, 25, 5),
        (5, 5, 5, 10, 10, 5, 25, 5),
        (10, 10, 5, 10, 10, 5, 25, 10),
    )
    # Repeat this eight-column display to keep the test inside the batch bounds.
    frames = tuple((edits, items * 16) for edits in changes)
    _, result = verify((tuple(reversed(fields)), frames))
    replies(tuple(row * 16 for row in expected), result)
    return tuple(fields)


def all_routes(fields):
    all_items = tuple(range(1728))
    changes = (
        tuple((f"wait_{j}", -1) for j in range(24)),
        tuple((f"wait_{j}", 0) for j in range(24)),
        tuple((f"wait_{j}", j * 30) for j in range(24)),
        (("wait_3", 90), ("wait_4", -1), ("pace_easy", 157)),
        (("min_fast", 1), ("pause_fast", 33), ("leg_0", 299)),
        (("leg_20", 1), ("leg_21", 1000), ("wait_4", 12)),
        (("wait_0", 299), ("wait_7", 301), ("wait_13", 30)),
        (),
    )
    frames = tuple((edits, all_items if j % 2 else all_items[::-1])
                   for j, edits in enumerate(changes))
    verify((fields, frames))


def main():
    assert type(workload.label()) is str
    assert re.fullmatch("[A-Za-z0-9 -]{1,60}", workload.label())
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            assert payload != previous.get(name)
            saved.append(verify(payload))
            frames = payload[1]
            total = sum(len(items) for _, items in frames)
            unique = sum(len(set(items)) for _, items in frames)
            print(seed, name, "frames", len(frames), "items", total,
                  "distinct within frames", unique, "changes", sum(len(c) for c, _ in frames))
        assert cases == workload.cases(seed)
        previous = cases
    all_routes(hand())
    for expected, actual in saved:
        replies(expected, actual)
    print("PASS including hand display, all 1728 itineraries and saved replies")


if __name__ == "__main__":
    main()
