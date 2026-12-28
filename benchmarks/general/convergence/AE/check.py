"""Type, contract and chronological replay checks for the quota histories."""

from random import Random

from workload import cases, special


def reference(table, initial, events):
    balance = initial
    for code in events:
        balance = table[code][balance]
    return balance


def verify(label, table, histories, saved):
    expected = tuple(reference(table, s, events) for s, events in histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(n) is int for n in answer)
    assert answer == expected
    saved.append((answer, expected))


def validate(seed):
    cases_by_label = cases(seed)
    assert type(cases_by_label) is dict and len(cases_by_label) == 1
    assert cases_by_label == cases(seed)
    label, payload = next(iter(cases_by_label.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple
    table, histories = payload
    assert type(table) is tuple and len(table) == 6
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 49 and max(row) < 49
        assert len(set(row)) > 1
        for s, result in enumerate(row):
            if code == 0:
                assert result == min(48, s + 4)
            else:
                cost = 1 << (code - 1)
                assert result == (s - cost if cost <= s else s)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for h in histories:
        assert type(h) is tuple
        initial, events = h
        assert type(initial) is int and 0 <= initial < 49
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
    total = sum(len(events) for _, events in histories)
    assert 32768 <= total <= 262144
    print("seed", seed, len(histories), "histories", total, "events")
    return label, table, histories


def main():
    saved = []
    label, table, first = validate(1)
    label2, table2, second = validate(2)
    assert (label, table) == (label2, table2) and first != second
    for histories in (first, second, (), tuple(reversed(first))):
        verify(label, table, histories, saved)

    # Exercise each transition, both sides of the idle threshold, mixtures
    # with denied jobs, and histories that preserve different opening balances.
    streams = [b""] + [bytes([code]) for code in range(len(table))]
    streams += [bytes(11), bytes(12), bytes(13) + b"\x05", bytes([5]) * 170,
                bytes([0, 3]) * 127, bytes([0, 5, 2, 4]) * 61,
                bytes([5]) * 256 + bytes([0, 1]) * 16 + b"\x05",
                bytes([5]) * 256 + bytes([2, 0]) * 24 + b"\x04\x04"]
    for events in streams:
        verify(label, table, tuple((s, events) for s in range(49)), saved)

    for seed in (1, 2):
        draw = Random(seed).random
        traces = []
        for i in range(60):
            events = bytes(0 if draw() < (i % 10) / 10 else 1 + int(5 * draw())
                           for _ in range(400 + i))
            traces.append((int(draw() * 49), events))
        verify(label, table, tuple(traces), saved)
    verify(label, table, ((47, bytes([0, 3]) * 32768),), saved)
    assert all(result == expected for result, expected in saved)
    print("All quota checks passed.")


if __name__ == "__main__":
    main()
