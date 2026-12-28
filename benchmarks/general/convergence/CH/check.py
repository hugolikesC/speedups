"""Compare full results against chronological transition replay."""

from itertools import product

from workload import cases, special


def _verify(label, table, histories):
    want = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        want.append(state)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == tuple(want)
    return got, tuple(want)


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
        label, job = next(iter(sample.items()))
        assert type(label) is str and len(label) <= 80 and label.isascii()
        assert all(part.isalpha() for part in label.split("-"))
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        assert type(table) is tuple and len(table) == 3
        for row, delta in zip(table, (-1, -4, 80)):
            assert type(row) is bytes and len(row) == 241
            assert all(x == min(240, max(0, b + delta)) for b, x in enumerate(row))
            assert len(set(row)) > 1
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        size = 0
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            initial, events = item
            assert type(initial) is int and 0 <= initial < 241
            assert type(events) is bytes and len(events) <= 65536
            assert all(code < 3 for code in events)
            size += len(events)
        assert 32768 <= size <= 262144
        if previous is not None:
            assert previous[:2] == (label, table) and previous[2] != histories
        previous = label, table, histories
        saved.append(_verify(label, table, histories))
        print(seed, len(histories), size)

    saved.append(_verify(label, table, ()))
    for event in (b"", b"\x00", b"\x01", b"\x02"):
        saved.append(_verify(label, table, tuple((b, event) for b in range(241))))

    for n in range(2, 7):
        for seq in product(range(3), repeat=n):
            _verify(label, table, tuple((b, bytes(seq)) for b in
                                        (0, 1, 3, 4, 79, 80, 159, 160, 161, 239, 240)))

    mono, color, grant = b"\x00", b"\x01", b"\x02"
    extremes = (mono * 65536, color * 60, grant * 4, (grant + color * 20) * 300,
                mono * 240 + grant * 3, grant * 3 + mono * 240,
                color * 20 + grant + color, grant + mono * 79 + grant + mono)
    batch = tuple((b, run) for run in extremes for b in (0, 73, 240))
    saved.append(_verify(label, table, batch + batch[::-1]))
    assert special(label, table, ((5, color + color + grant + mono),)) == (79,)
    assert all(reply == expected for reply, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
