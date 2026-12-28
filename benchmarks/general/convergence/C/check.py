"""Compare replay, a case-by-case packing model and the manual implementation."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    results = []
    for state, log in histories:
        for event in log:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def model(initial, log):
    size, fill = (6, initial) if initial < 6 else (12, initial - 6)
    for event in log:
        if event == 0:
            fill += 1
            if fill == size:
                fill = 0
        elif event == 1:
            continue
        elif event == 2:
            fill = 0
        elif event == 3:
            size, fill = 6, 0
        elif event == 4:
            size, fill = 12, 0
        else:
            raise AssertionError(event)
    return fill if size == 6 else 6 + fill


def verify(label, table, histories):
    expected = replay(table, histories)
    assert expected == tuple(model(s, log) for s, log in histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected, (histories, actual, expected)
    return actual, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, payload = next(iter(jobs.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 5
    assert all(type(row) is bytes and len(row) == 18 and max(row) < 18 for row in table)
    assert tuple(i for i, row in enumerate(table) if len(set(row)) == 1) == (3, 4)
    assert type(histories) is tuple and len(histories) == 120
    total = 0
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        state, log = history
        assert type(state) is int and 0 <= state < 18
        assert type(log) is bytes and 280 <= len(log) <= 400 and max(log) < 5
        total += len(log)
    assert 32768 <= total <= 262144
    print("Seed", seed, "has", total, "event bytes")
    return label, table, histories


def main():
    label, table, histories = generated(1)
    saved, expected = verify(label, table, histories)
    label2, table2, histories2 = generated(2)
    assert (label, table) == (label2, table2) and histories != histories2
    verify(label2, table2, histories2)
    verify(label, table, ())

    # Every start and word of length zero through four, including each
    # individual transition. Keep only one small batch at a time.
    for length in range(5):
        for word in product(range(5), repeat=length):
            log = bytes(word)
            verify(label, table, tuple((s, log) for s in range(18)))

    example = (4, bytes((0, 1, 0, 4, 0, 2, 0, 0)))
    assert verify(label, table, (example,))[0] == (8,)
    verify(label, table, (example, (17, bytes(65536)), (0, b""), example,
                          (5, bytes((4, 0, 1, 0, 3)) * 1000), (6, b"")))
    assert saved == expected
    print("Both streams, short histories, long logs and saved answers passed.")


if __name__ == "__main__":
    main()
