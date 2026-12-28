"""Check the transition table and the application rule independently."""

import workload


def reference(histories):
    answers = []
    for carry, pixels in histories:
        for ink in pixels:
            carry += ink
            if carry >= 255:
                carry -= 255
        answers.append(carry)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(histories)
    for (initial, events), answer in zip(histories, expected):
        state = initial
        for event in events:
            state = table[event][state]
        assert state == answer
    got = workload.special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def validate(table, histories):
    assert type(table) is tuple and len(table) == 256
    for transitions in table:
        assert type(transitions) is bytes and len(transitions) == 255
        assert sorted(transitions) == list(range(255))
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        carry, pixels = pair
        assert type(carry) is int and 0 <= carry < 255
        assert type(pixels) is bytes and len(pixels) <= 65536
        total += len(pixels)
    assert 32768 <= total <= 262144
    return total


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        assert jobs == workload.cases(seed)
        (label,) = jobs
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(jobs[label]) is tuple
        table, histories = jobs[label]
        total = validate(table, histories)
        if previous is not None:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        saved.append(verify(label, table, histories))
        print(seed, len(histories), total)

    saved.append(verify(label, table, ()))
    saved.append(verify(label, table, tuple((s, b"") for s in range(255))))
    saved.append(verify(label, table, ((200, bytes((90, 0, 255, 20))),)))
    assert saved[-1][0] == (55,)
    for ink in range(256):
        pixels = bytes([ink])
        verify(label, table, tuple((s, pixels) for s in range(255)))
    for pixels in (bytes((0, 255)) * 64, bytes(range(256)), histories[0][1]):
        answers, expected = verify(label, table, tuple((s, pixels) for s in range(255)))
        assert len(set(answers)) == 255
        saved.append((answers, expected))
    long_row = bytes(range(256)) * 256
    mixed = ((254, long_row), (1, b""), (0, bytes([255])), (254, long_row))
    saved.append(verify(label, table, mixed))
    for actual, expected in saved:
        assert actual == expected
    print("ok")


if __name__ == "__main__":
    main()
