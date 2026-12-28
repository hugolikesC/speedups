"""Run with python3 -B check.py. Uses chronological replay as the oracle."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def verify(label, table, histories):
    expected = reference(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    label, = jobs
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and not set("[]|").intersection(label)
    assert type(jobs[label]) is tuple
    table, histories = jobs[label]
    assert type(table) is tuple and len(table) == 109
    assert all(type(row) is bytes and len(row) == 256 for row in table)
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [21, 22]
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        initial, events = history
        assert type(initial) is int and 0 <= initial < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
    total = sum(len(e) for _, e in histories)
    assert 32768 <= total <= 262144
    saved = verify(label, table, histories)
    assert cases(seed) == jobs
    print(seed, len(histories), total)
    return label, table, histories, saved


def singles(label, table):
    # Independent pixel-by-pixel interpretation, with no bit masks.
    spans = [(a, b) for a in range(8) for b in range(a + 1, 9)]
    for code, row in enumerate(table):
        for initial in range(256):
            pixels = list(f"{initial:08b}")
            if code == 108:
                pixels.reverse()
            else:
                a, b = spans[code // 3]
                for i in range(a, b):
                    pixels[i] = ("1", "0", "1" if pixels[i] == "0" else "0")[code % 3]
            assert int("".join(pixels), 2) == row[initial]
        event = bytes([code])
        for start in (0, 128):
            verify(label, table, tuple((x, event) for x in range(start, start + 128)))


def main():
    label, table, first, saved = generated(1)
    other, second_table, second, second_saved = generated(2)
    assert other == label and second_table == table and first != second
    singles(label, table)
    verify(label, table, ())
    for start in (0, 128):
        verify(label, table, tuple((s, b"") for s in range(start, start + 128)))

    example = (0, bytes([3, 108, 2]))
    assert verify(label, table, (example,)) == (131,)
    # Exhaust short mixtures of partial writes, inversion and reflection.
    tests = (0, 1, 5, 9, 88, 108)
    group = []
    for codes in product(tests, repeat=4):
        for initial in (0, 37, 255):
            group.append((initial, bytes(codes)))
            if len(group) == 128:
                verify(label, table, tuple(group))
                group.clear()
    verify(label, table, tuple(group))

    long = bytes([108, 23, 2, 5]) * 16384
    verify(label, table, ((71, long), (143, b""), example, (71, long)))
    assert verify(label, table, first[::-1]) == saved[::-1]
    assert saved == reference(table, first)
    assert second_saved == reference(table, second)
    print("OK")


if __name__ == "__main__":
    main()
