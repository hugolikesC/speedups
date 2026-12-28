"""Standalone verification for the bicycle inventory example."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for start, events in histories:
        stock = start
        for code in events:
            stock = table[code][stock]
        answers.append(stock)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def verify(seed):
    generated = cases(seed)
    assert type(generated) is dict and len(generated) == 1
    label, = generated
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80
    job = generated[label]
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 2
    assert all(type(row) is bytes and len(row) == 97 for row in table)
    for stock in range(97):
        assert table[0][stock] == max(0, stock - 1)
        assert table[1][stock] == min(96, stock + 1)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        start, events = pair
        assert type(start) is int and 0 <= start <= 96
        assert type(events) is bytes and len(events) <= 65536
        assert all(code in (0, 1) for code in events)
    volume = sum(len(events) for _, events in histories)
    assert 32768 <= volume <= 262144
    openings = {stock for stock, _ in histories}
    assert {0, 1, 95, 96} <= openings
    saved = compare(label, table, histories)
    assert cases(seed) == generated
    print(seed, len(histories), volume, len(openings))
    return label, table, histories, saved


def boundaries(label, table):
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in range(97)))
    for code in (0, 1):
        compare(label, table, tuple((s, bytes([code])) for s in range(97)))
    for length in range(7):
        for state in (0, 1, 48, 95, 96):
            compare(label, table, tuple((state, bytes(seq))
                                        for seq in product((0, 1), repeat=length)))
    out, back = b"\x00", b"\x01"
    for k in (31, 32, 33, 63, 64, 65, 95, 96, 97, 128):
        streams = (out * k, back * k, (out + back) * k, (back + out) * k,
                   back * k + out * 64, out * k + back * 64,
                   (back + out) * 17 + back * k + out * 63,
                   back * 31 + out * k + back * 33 + out * 26)
        for stream in streams:
            compare(label, table, tuple((s, stream) for s in range(97)))
    compare(label, table, ((0, (out + back) * 32768), (96, back * 65536),
                           (32, out * 65536)))
    assert special(label, table, ((1, bytes((0, 0, 1, 1))),)) == (2,)


def main():
    print("seed histories event_bytes distinct_openings")
    a, t, h, first = verify(1)
    b, u, k, second = verify(2)
    assert (a, t) == (b, u) and h != k
    boundaries(a, t)
    assert first[0] == first[1] and second[0] == second[1]
    print("All inventory checks passed")


if __name__ == "__main__":
    main()
