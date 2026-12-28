"""Differential checks against a chronological raster scan."""

from workload import cases, special


def reference(initial, pixels):
    state = initial
    for pixel in pixels:
        state = (state + pixel) // 2
    return state


def verify(label, table, histories):
    expected = tuple(reference(s, data) for s, data in histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == expected
    return answer, expected


def check_edges(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(256)))
    for x, transition in enumerate(table):
        assert type(transition) is bytes and len(transition) == 256
        assert transition[0] != transition[-1]
        single = tuple((s, bytes((x,))) for s in range(256))
        answer, _ = verify(label, table, single)
        assert answer == tuple(transition)

    strips = (
        bytes(range(7)), bytes(range(8)), bytes(range(9)), b"\0" * 8,
        b"\0" * 7 + b"\x02", b"\xff" * 8, bytes((102, 99)) * 8,
        bytes((88, 110, 101)) + bytes((100,)) * 27,
        bytes((0, 255, 255, 0, 0, 255, 0, 255, 0, 255)),
    )
    for pixels in strips:
        verify(label, table, tuple((s, pixels) for s in range(255, -1, -1)))

    # Adjacent states can remain distinct through arbitrarily many steps.
    alternating = bytes((102, 99)) * 32768
    flat = bytes((100,)) * 4096
    inputs = ((99, alternating), (100, alternating), (80, bytes((120, 160))),
              (0, flat), (255, flat), (99, alternating))
    answer, _ = verify(label, table, inputs)
    assert answer == (99, 100, 130, 99, 100, 99)


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 80 and all(c.isalpha() or c == "-" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 256
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, data = pair
            assert type(initial) is int and 0 <= initial < 256
            assert type(data) is bytes and len(data) == 4096
        assert 32768 <= sum(len(data) for _, data in histories) <= 262144
        if previous is not None:
            assert previous[:2] == (label, table) and previous[2] != histories
        previous = label, table, histories
        saved.append(verify(label, table, histories))
    check_edges(label, table)
    assert all(answer == expected for answer, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
