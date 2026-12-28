"""Check the entire observable result against independent frame-by-frame ranking."""

import re

import workload as w


def _integer(value):
    assert type(value) is int and abs(value) < 2**63


def _packed_size(value):
    data = repr(value)
    assert data.isascii() and len(data) <= 1 << 20


def _pairs(entries):
    assert type(entries) is tuple
    fields = {}
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 2
        key, value = entry
        assert type(key) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", key)
        assert key not in fields
        _integer(value)
        fields[key] = value
    return fields


def _bounds(branches):
    bounds = {}
    for b in range(branches):
        bounds[f"mode_{b}"] = 2
        bounds[f"closing_{b}"] = 1
    for code in range(8 * branches):
        bounds[f"holds_{code}"] = 10_000
        bounds[f"queue_{code}"] = 100_000
    return bounds


def _reference(payload):
    assert type(payload) is tuple and len(payload) == 2
    _packed_size(payload)
    initial, frames = payload
    state = _pairs(initial)
    assert 1 <= len(state) <= 128
    branches = len(state) // 18
    bounds = _bounds(branches)
    assert bounds.keys() == state.keys()
    assert all(0 <= v <= bounds[key] for key, v in state.items())
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    want = w.k()
    _integer(want)
    assert want == 8

    answers = []
    last_bands = None
    last_items = None
    total = distinct = unchanged = certified = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        updates = _pairs(changes)
        assert updates.keys() <= state.keys()
        assert all(0 <= v <= bounds[key] for key, v in updates.items())
        state.update(updates)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= want <= min(256, len(items))
        points = []
        for code in items:
            _integer(code)
            assert 0 <= code < 8 * branches
            raw = w.score(code, state.__getitem__)
            _integer(raw)
            value = w.post(raw)
            _integer(value)
            assert 0 <= value <= 8
            points.append(value)
        order = sorted(range(len(items)), key=lambda i: (-points[i], i))
        winners = tuple(order[:want])

        # Audit the cutoff condition over the entire code domain independently.
        bands = tuple(w.post(w.score(i, state.__getitem__)) for i in range(branches * 8))
        if items == last_items:
            unchanged += 1
            floor = last_bands[items[answers[-1][-1]]]
            if all(a == b or max(a, b) < floor for a, b in zip(last_bands, bands)):
                certified += 1
                assert answers[-1] == winners
        answers.append(winners)
        total += len(items)
        distinct += len(set(items))
        last_items, last_bands = items, bands
    assert 1024 <= total <= 24000
    return tuple(answers), (total, distinct, unchanged, certified)


def _check(payload):
    expected, counts = _reference(payload)
    actual = w.special(payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    _packed_size(actual)
    for answer, (_, items) in zip(actual, payload[1]):
        assert type(answer) is tuple and len(answer) == w.k()
        assert len(set(answer)) == len(answer)
        for position in answer:
            _integer(position)
            assert 0 <= position < len(items)
    assert actual == expected
    return counts


def _example():
    state = {"mode_0": 0, "closing_0": 0}
    for i, count in enumerate((1, 2, 5, 0, 0, 0, 0, 0)):
        state[f"holds_{i}"] = count
    for i, count in enumerate((1, 0, 0, 40, 2, 29, 35, 0)):
        state[f"queue_{i}"] = count
    # Only the ten leading slots are needed to describe the board.
    slots = (4, 1, 0, 2, 3, 6, 5, 1, 7, 4) + (7,) * 118
    changes = (
        (("mode_0", 2),),
        (("queue_0", 31),),
        (("holds_0", 0),),
        (("mode_0", 1), ("closing_0", 1)),
        (("mode_0", 0), ("queue_7", 70)),
        (("holds_7", 8), ("queue_5", 100_000)),
        (("mode_0", 2), ("closing_0", 0), ("holds_2", 8)),
        (),
        (("holds_7", 0),),
        (("queue_7", 0),),
    )
    frames = tuple((delta, slots if index < 7 else slots[::-1])
                   for index, delta in enumerate(changes))
    payload = (tuple(reversed(state.items())), frames)
    first = (3, 1, 2, 7, 4, 5, 6, 0)
    zeros = (0, 1, 2, 3, 4, 5, 6, 7)
    expected = (
        first, first, (3, 1, 7, 2, 4, 5, 6, 0), (3, 1, 7, 0, 2, 4, 5, 6),
        zeros, zeros, (3, 8, 10, 11, 12, 13, 14, 15), zeros,
        (124, 120, 126, 0, 1, 2, 3, 4), (124, 120, 126, 121, 122, 123, 125, 118),
    )
    _check(payload)
    assert w.special(payload) == expected


def _cutoff_tie():
    state = dict.fromkeys(_bounds(2), 0)
    state.update(mode_0=2, mode_1=2, holds_1=10_000, holds_8=1,
                 queue_0=30, queue_2=40)
    slots = (0, 1, 1, 1, 1, 1, 8, 8, 2)
    frames = (
        ((), slots),
        ((("queue_0", 31),), slots),
        ((("queue_0", 30),), slots),
        ((("mode_1", 0),), slots[1:]),
        ((("mode_0", 0),), (0,) * 2040 + slots[1:]),
        ((("mode_0", 2),), (0,) * 2040 + slots[1:]),
        ((("mode_1", 2),), (0,) * 2040 + slots[1:]),
        ((), slots),
    )
    payload = (tuple(state.items()), frames)
    _check(payload)
    before, tied, after = w.special(payload)[:3]
    assert before == after == (1, 2, 3, 4, 5, 6, 7, 8)
    assert tied == (1, 2, 3, 4, 5, 6, 7, 0)


def main():
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    _example()
    _cutoff_tie()
    print("seed stream slots distinct-within-frame same-sequence certified-replays")
    previous = None
    for seed in (1, 2):
        samples = w.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert w.cases(seed) == samples
        for stream, payload in samples.items():
            assert previous is None or previous[stream] != payload
            counts = _check(payload)
            assert 3000 <= counts[0] <= 8000
            initial, frames = payload
            prefix = (initial, frames[:18])
            saved = w.special(prefix)
            assert saved == _reference(prefix)[0]
            assert w.special(payload)[:18] == saved
            assert w.label() == name
            print(seed, stream, *counts)
        assert samples == w.cases(seed)
        previous = samples
    print("All checks passed.")


if __name__ == "__main__":
    main()
