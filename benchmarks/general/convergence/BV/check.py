"""Forward replay, domain rules, boundaries and answer stability."""

from workload import cases, special


def _forward(table, histories):
    result = []
    for q, events in histories:
        for event in events:
            q = table[event][q]
        result.append(q)
    return tuple(result)


def _verify(name, table, histories):
    expected = _forward(table, histories)
    got = special(name, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def _sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    name, job = next(iter(data.items()))
    assert type(name) is str and 1 <= len(name) <= 80
    assert name.isascii() and name.isprintable() and not set(name) & set("[]|")
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 24
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 201 and max(row) <= 200
        assert len(set(row)) > 1
        amount = code % 12 + 1
        for q, target in enumerate(row):
            if code < 12:
                assert target == q + min(200 - q, amount)
            else:
                assert target == q - min(q, amount)
    assert type(histories) is tuple and len(histories) == 72
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        start, events = pair
        assert type(start) is int and 0 <= start <= 200
        assert type(events) is bytes and 600 <= len(events) <= 1500
        assert max(events) < 24
    starts = {q for q, _ in histories}
    assert len(starts) == 72 and {0, 1, 2, 198, 199, 200} <= starts
    count = sum(len(events) for _, events in histories)
    assert 32768 <= count <= 262144
    print("seed", seed, "histories", len(histories), "events", count)
    return name, table, histories


def main():
    name, table, first = _sample(1)
    other, second_table, second = _sample(2)
    assert name == other and table == second_table and first != second
    saved = [_verify(name, table, first), _verify(name, table, second)]
    _verify(name, table, ())
    for e in range(24):
        _verify(name, table, tuple((q, bytes([e])) for q in range(201)))

    # Check both sides of full saturation and the forward/reverse cutover.
    streams = [b"", bytes((0, 12)) * 140, bytes(range(24)) * 9]
    for code in (0, 12):
        for n in (199, 200, 201):
            streams.append(bytes([code]) * n)
    for code in (11, 23):
        for n in (16, 17):
            streams.append(bytes([code]) * n)
        streams.append(bytes([34 - code]) * 19 + bytes([code]) * 18
                       + bytes((4, 22, 1, 12)))
    for events in streams:
        _verify(name, table, tuple((q, events) for q in range(200, -1, -1)))
    sample = ((197, bytes((6, 23, 1))), (3, bytes((16, 1))), (197, b""))
    assert special(name, table, sample) == (190, 2, 197)
    assert special(name, table, first) == saved[0][0]
    assert all(answer == expected for answer, expected in saved)
    print("OK: all 4824 single transitions, boundaries, ordered and saved answers")


if __name__ == "__main__":
    main()
