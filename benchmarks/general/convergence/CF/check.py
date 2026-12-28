"""Compare the mask solver with chronological replay."""

from random import Random

from workload import cases, special


def reference(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def checked(label, table, histories):
    expected = reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def inputs(seed):
    fixtures = cases(seed)
    assert type(fixtures) is dict and len(fixtures) == 1
    label, = fixtures
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c == "-" for c in label)
    payload = fixtures[label]
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 16
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and len(set(row)) > 1
        delta = code + 1 if code < 8 else 7 - code
        for state in range(256):
            assert row[state] == min(255, max(0, state + delta))
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        state, events = pair
        assert type(state) is int and 0 <= state <= 255
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 16 for e in events)
    assert 32768 <= sum(len(e) for _, e in histories) <= 262144
    assert fixtures == cases(seed)
    return label, table, histories


def main():
    label, table, first = inputs(1)
    name, other, second = inputs(2)
    assert name == label and table == other and first != second
    saved = [checked(label, table, batch) for batch in (first, second)]
    checked(label, table, ())
    checked(label, table, tuple((s, b"") for s in range(256)))
    checked(label, table, tuple((s, bytes([e])) for s in range(256) for e in range(16)))

    # Exercise both sides of the short-history cutoff, exact saturation,
    # overshoot in either direction, and clipping followed by reversal.
    patterns = (
        bytes([7]) * 31, bytes([15]) * 32, bytes([7]) * 33,
        bytes([0]) * 254, bytes([8]) * 255,
        bytes([7]) * 42 + bytes([15]) * 7,
        bytes([15]) * 42 + bytes([7]) * 7,
        bytes([0, 8]) * 48, bytes([8, 0]) * 48,
    )
    for pattern in patterns:
        checked(label, table, tuple((s, pattern) for s in range(256)))
    checked(label, table, ((103, bytes([7, 15]) * 32768),))
    for seed in (1, 2):
        rng = Random(seed)
        mixed = tuple((int(rng.random() * 256),
                       bytes(int(rng.random() * 16) for _ in range(n)))
                      for n in range(192))
        checked(label, table, mixed)
    assert all(result == expected for result, expected in saved)
    print("ok")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
