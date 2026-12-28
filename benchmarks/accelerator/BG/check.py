"""Bounded differential and structural checks for model railway previews."""

import re

import workload as w


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def packed(value):
    assert type(value) is tuple
    data = repr(value)
    assert data.isascii() and len(data) <= 2**20
    return data


def fields(pairs):
    assert type(pairs) is tuple
    values = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in values
        integer(value)
        assert -90 <= value <= 90
        values[key] = value
    return values


def direct(payload):
    initial, frames = payload
    state = fields(initial)
    assert set(state) == {f"exit_{i}" for i in range(96)}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    result = []
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        update = fields(changes)
        assert state.keys() >= update.keys()
        state.update(update)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        answers = []
        for item in items:
            integer(item)
            assert 0 <= item < 96 * 24
            seconds = w.score(item, state.__getitem__)
            integer(seconds)
            assert -1 <= seconds <= 23 * 90
            slots = w.post(seconds)
            integer(slots)
            assert slots == (-1 if seconds < 0 else -(-seconds // 15))
            answers.append(slots)
        result.append(tuple(answers))
    assert 1024 <= count <= 24000
    return tuple(result)


def verify(payload, expected=None):
    original = packed(payload)
    reference = direct(payload)
    packed(reference)
    if expected is not None:
        assert reference == expected
    actual = w.special(payload)
    packed(actual)
    assert actual == reference
    for frame in actual:
        assert type(frame) is tuple
        for answer in frame:
            integer(answer)
    assert packed(payload) == original


def hand_example():
    # 0 to 5 takes 8 + 8 seconds via 2. Block 7 is reachable but held.
    values = [15] * 96
    values[0], values[2], values[7], values[22], values[24] = 8, -8, 0, 7, 30
    initial = tuple((f"exit_{b}", values[b]) for b in reversed(range(96)))
    requests = (2, 5, 7, 4, 0, 22 * 24 + 2, 24 * 24 + 2, 5)
    first = (1, 2, 3, -1, 0, 1, 2, 2)
    rows = (
        ((), first),
        ((("exit_2", 7), ("exit_24", 31)), (1, -1, -1, 1, 0, 1, 3, -1)),
        ((("exit_4", -15),), (1, -1, 2, 1, 0, 1, 3, -1)),
        ((("exit_0", 0),), (-1, -1, -1, -1, 0, -1, 3, -1)),
        ((("exit_0", 8), ("exit_2", -8), ("exit_4", 15), ("exit_24", 30)), first),
        ((), first),
        ((("exit_7", 0),), first),
        ((), first),
    )
    # Repeat to meet the payload minimum, alternating position order.
    frames = tuple((edits, (requests[::-1] if i % 2 else requests) * 16)
                   for i, (edits, _) in enumerate(rows))
    expected = tuple((row[::-1] if i % 2 else row) * 16
                     for i, (_, row) in enumerate(rows))
    verify((initial, frames), expected)


def all_pairs():
    # Initially each circuit is one 24-block cycle through both tracks.
    initial = tuple((f"exit_{b}", -90 if b % 24 >= 22 else 90) for b in range(96))
    state = dict(initial)
    calls = 0

    def read(field):
        nonlocal calls
        calls += 1
        return state[field]

    lap = tuple(range(0, 24, 2)) + tuple(range(1, 24, 2))
    for item in range(2304):
        start, end = divmod(item, 24)
        distance = (lap.index(end) - lap.index(start % 24)) % 24
        assert w.score(item, read) == 90 * distance
    assert calls == 96 * sum(range(24))
    print("Initial all-pairs sweep", calls, "direct exit reads")

    first, last = tuple(range(2048)), tuple(range(2048, 2304))
    frames = []
    for edits in ((), (("exit_0", 0), ("exit_95", 90)),
                  (("exit_0", 90), ("exit_22", 90), ("exit_23", 90)),
                  tuple((f"exit_{b}", 0) for b in range(96))):
        frames.extend(((edits, first), ((), last)))
    verify((initial, tuple(frames)))


def main():
    label = w.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    hand_example()
    all_pairs()
    prior = {}
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == w.cases(seed)
        for name, payload in streams.items():
            verify(payload)
            assert payload != prior.get(name)
            prior[name] = payload
            total = sum(len(items) for _, items in payload[1])
            assert 3000 <= total <= 8000
            print(seed, name, len(payload[1]), "frames", total, "requests")
    assert w.label() == label
    print("Hand example, all pairs and generated streams passed")


if __name__ == "__main__":
    main()
