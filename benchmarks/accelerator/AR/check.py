"""Verify every ordered preview and the field dependencies of library returns."""

import re

import workload


def integer(value):
    return type(value) is int and abs(value) < 2**63


def schema():
    limits = {}
    for title in range(48):
        limits[f"shelf_{title}"] = (0, 2)
        limits[f"hold_{title}"] = (0, 4)
    for branch in range(4):
        limits[f"crew_{branch}"] = (0, 6)
        limits[f"trip_{branch}"] = (-1, 90)
    for lane in range(16):
        limits[f"ahead_{lane}"] = (0, 120)
    return limits


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    limits = schema()

    def fields(pairs):
        assert type(pairs) is tuple
        names = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            key, value = pair
            assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
            assert key in limits and key not in names
            low, high = limits[key]
            assert integer(value) and low <= value <= high
            names.add(key)
        return names

    assert fields(initial) == set(limits) and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(item) and 0 <= item < 192 for item in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    return total


def direct(payload):
    initial, frames = payload
    state = dict(initial)
    output = []
    for changes, items in frames:
        state.update(changes)
        answer = []
        for item in items:
            raw = workload.score(item, state.__getitem__)
            assert integer(raw) and (raw == -1 or 1 <= raw <= 574)
            band = workload.post(raw)
            assert integer(band) and 0 <= band <= 25
            answer.append(band)
        output.append(tuple(answer))
    return tuple(output)


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    assert len(repr(result).encode("ascii")) <= 1 << 20
    for i, (frame, wanted) in enumerate(zip(result, expected)):
        assert type(frame) is tuple and all(integer(x) for x in frame)
        assert frame == wanted, (i, frame, wanted)


def verify(payload, saved, hand=None):
    total = validate(payload)
    expected = direct(payload)
    if hand is not None:
        exact(expected, hand)
    actual = workload.special(payload)
    exact(actual, expected)
    saved.append((actual, expected))
    return total, expected


def hand_check(saved):
    state = {key: 0 for key in schema()}
    state["shelf_1"] = 1
    for b, trip in enumerate((0, 4, 9, 14)):
        state[f"trip_{b}"] = trip
        state[f"crew_{b}"] = 1

    straight = tuple(range(8))
    shifted = (7, 0, 0, 2, 5, 4, 3, 6)
    # Repeat the small example to keep the total inside the stream contract.
    steps = (
        ((), straight, (1, 1, 2, 3, 1, 2, 3, 4)),
        ((("hold_0", 2), ("ahead_13", 2)), straight, (2, 2, 2, 2, 1, 2, 3, 4)),
        ((("shelf_0", 2), ("ahead_13", 1)), straight, (2, 2, 2, 2, 1, 2, 3, 4)),
        ((("crew_1", 0),), straight, (0, 0, 0, 0, 1, 0, 3, 4)),
        ((("hold_0", 0), ("ahead_8", 40), ("trip_3", -1)), straight,
         (25, 0, 3, 0, 1, 0, 3, 0)),
        ((("crew_1", 2), ("ahead_9", 3), ("trip_3", 14)), straight,
         (25, 3, 3, 4, 1, 2, 3, 4)),
        ((), shifted, (4, 25, 25, 3, 2, 1, 4, 3)),
        ((("hold_1", 4), ("ahead_15", 4)), shifted, (5, 25, 25, 3, 5, 5, 4, 5)),
    )
    payload = (tuple(state.items()), tuple((edits, items * 16) for edits, items, _ in steps))
    verify(payload, saved, tuple(answer * 16 for _, _, answer in steps))

    # Read only the relevant route. Releasing a hold reveals the new shelf.
    calls = []

    def read(field):
        calls.append(field)
        return state[field]

    state.update(hold_0=2, shelf_0=2)
    assert workload.score(0, read) == 6
    assert calls == ["hold_0", "trip_1", "crew_1", "ahead_13"]
    calls.clear()
    state["hold_0"] = 0
    assert workload.score(0, read) == 4
    assert calls == ["hold_0", "trip_0", "crew_0", "shelf_0", "ahead_8"]
    calls.clear()
    state["trip_0"] = -1
    assert workload.score(0, read) == -1
    assert calls == ["hold_0", "trip_0"]


def extremes(saved):
    limits = schema()
    initial = tuple((name, low) for name, (low, high) in limits.items())
    all_high = tuple((name, high) for name, (low, high) in reversed(tuple(limits.items())))
    codes = tuple(range(192))
    changes = (
        all_high,
        tuple((f"hold_{i}", 0) for i in range(48)),
        tuple((f"crew_{b}", 1) for b in range(4)),
        (("crew_0", 0), ("ahead_8", 0), ("trip_0", 90)),
        (("trip_0", -1), ("crew_0", 1)),
        (("trip_0", 0), ("shelf_47", 1), ("hold_47", 1)),
        initial,
        (),
    )
    requests = (codes, codes[::-1], codes, (191,) * 8, codes, codes * 2, codes, codes)
    payload = (initial, tuple(zip(changes, requests)))
    verify(payload, saved)
    for minutes in range(1, 575):
        quotient, remainder = divmod(minutes, 5)
        wanted = min(25, quotient + int(remainder > 0))
        assert workload.post(minutes) == wanted
    assert workload.post(-1) == 0


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    previous = None
    saved = []
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(k) is str for k in streams)
        assert streams == workload.cases(seed)
        for name, payload in streams.items():
            if previous is not None:
                assert previous[name][0] != payload[0] and previous[name][1] != payload[1]
            total, answers = verify(payload, saved)
            initial, frames = payload
            moved = sum(a[1] != b[1] for a, b in zip(frames, frames[1:]))
            different = sum(a != b for a, b in zip(answers, answers[1:]))
            assert moved and different and any(len(set(v)) < len(v) for _, v in frames)
            assert workload.cases(seed)[name] == payload
            # Reordering the distinct updates must preserve the complete reply.
            reordered = (initial[::-1], tuple((edits[::-1], items) for edits, items in frames))
            exact(workload.special(reordered), answers)
            print(seed, name, "frames", len(frames), "items", total,
                  "replacements", sum(len(e) for e, _ in frames),
                  "list changes", moved, "answer changes", different)
        previous = streams
    hand_check(saved)
    extremes(saved)
    for result, expected in saved:
        exact(result, expected)
    print("All checks passed.")


if __name__ == "__main__":
    main()
