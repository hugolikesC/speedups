"""Compare the specialist with literal chronological replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        result.append(state)
    return tuple(result)


def check(label, table, histories):
    expected = replay(table, histories)
    answers = special(label, table, histories)
    assert type(answers) is tuple and all(type(x) is int for x in answers)
    assert answers == expected
    return answers, expected


def validate(table, histories):
    assert type(table) is tuple and len(table) == 14
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 241 and max(row) <= 240
        for t, actual in enumerate(row):
            if code <= 10:
                want = t - code if t >= code else 0
            elif code == 11:
                want = 240
            elif code == 12:
                want = 140
            else:
                want = t if t > 140 else 140
            assert actual == want
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 241
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < len(table) for code in events)
        total += len(events)
    assert 32768 <= total <= 262144
    return total


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and cases(seed) == sample
        label, payload = next(iter(sample.items()))
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 80 and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        total = validate(table, histories)
        starts = {s for s, _ in histories}
        assert min(starts) <= 1 and max(starts) >= 239
        print(seed, "histories, bytes, distinct starts", len(histories), total, len(starts))
        saved.append(check(label, table, histories))
        if previous is not None:
            assert previous[:2] == (label, table) and previous[2] != histories
        previous = label, table, histories

    check(label, table, ())
    check(label, table, tuple((s, b"") for s in range(241)))
    for code in range(14):
        check(label, table, tuple((s, bytes([code])) for s in range(241)))

    for initial in (0, 1, 139, 140, 141, 239, 240):
        batch = tuple((initial, bytes(seq)) for seq in product((0, 1, 10, 11, 12, 13), repeat=4))
        check(label, table, batch)
    mixed = (
        (170, bytes([10, 13, 10, 10, 10, 13, 4])),
        (240, bytes([13, 10, 13, 7])),
        (240, bytes([10])*24 + bytes([13, 13, 10])),
        (140, bytes([12, 11, 12, 0, 13, 5])),
        (1, bytes([11, 12, 11])),
        (239, bytes(65536)),
        (0, bytes([13, 1])*32768),
        (240, bytes([9])*65536),
    )
    result, _ = check(label, table, mixed)
    assert result == (136, 223, 130, 135, 240, 239, 139, 0)
    check(label, table, mixed[::-1] + mixed[:2])
    assert all(answer == expected for answer, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
