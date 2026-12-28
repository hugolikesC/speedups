"""Check the specialized calculation against chronological table replay."""

from random import Random

from workload import cases, special


def replay(table, histories):
    answer = []
    for state, samples in histories:
        for event in samples:
            state = table[event][state]
        answer.append(state)
    return tuple(answer)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected
    return actual


def edges(label, table):
    assert verify(label, table, ()) == ()
    for base in (0, 128):
        starts = range(base, base + 128)
        verify(label, table, tuple((s, b"") for s in starts))
        for event in range(256):
            one = bytes((event,))
            verify(label, table, tuple((s, one) for s in starts))

    # Straddle every possible fixed cutoff, including the block skip boundary.
    for level in range(256):
        prefix = bytes((255 - level, level))
        histories = tuple((s, prefix + bytes((level,))*n)
                          for s in (0, max(0, level-1), level, 255)
                          for n in (5, 6, 7, 8, 9, 63, 64, 71, 72, 73, 136))
        verify(label, table, histories)

    # Only the first event differs. All later events preserve the distinction.
    rest = bytes((100,)) * 65535
    assert verify(label, table, ((0, b"\xc7" + rest), (0, b"\xc8" + rest))) == (99, 100)
    alternating = b"\x00\xff" * 32768
    assert verify(label, table, ((169, alternating), (170, alternating))) == (169, 170)
    assert verify(label, table, ((0, bytes(8)), (255, bytes(8)))) == (0, 0)


def main():
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        (label, payload), = batch.items()
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple
        table, histories = payload
        assert type(table) is tuple and len(table) == 256
        for event, row in enumerate(table):
            assert type(row) is bytes and len(row) == 256
            assert len(set(row)) > 1
            assert all(v == (s + event) >> 1 for s, v in enumerate(row))
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            initial, samples = item
            assert type(initial) is int and 0 <= initial < 256
            assert type(samples) is bytes and len(samples) <= 65536
        assert 32768 <= sum(len(e) for _, e in histories) <= 262144
        saved.append((label, table, histories, verify(label, table, histories)))

        draw = Random(seed).random
        extra = tuple((int(draw()*256), bytes(int(draw()*256) for _ in range(n)))
                      for n in range(96))
        verify(label, table, extra)

    assert saved[0][:2] == saved[1][:2] and saved[0][2] != saved[1][2]
    edges(label, table)
    for name, transitions, histories, original in reversed(saved):
        assert original == replay(transitions, histories)
        assert verify(name, transitions, histories[::-1]) == original[::-1]
    print("OK")


if __name__ == "__main__":
    main()
