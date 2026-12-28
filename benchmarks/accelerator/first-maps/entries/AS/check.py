"""Check the shelf labels and all six choices of carton orientation."""

import application


def _geometry(item):
    address, shelf, carton = item.split(b" ")
    limits = tuple(int(value) for value in shelf.split(b"x"))
    edges = tuple(int(value) for value in carton.split(b"x"))
    best = 0
    result = address + b" HOLD"
    for horizontal in range(3):
        for front_to_back in range(3):
            if horizontal == front_to_back:
                continue
            vertical = 3 - horizontal - front_to_back
            axes = (horizontal, front_to_back, vertical)
            count = 1
            for space, axis in zip(limits, axes):
                count *= space // edges[axis]
            if count > best:
                best = count
                turn = bytes(b"LWH"[axis] for axis in axes)
                result = b" ".join((address, str(count).encode("ascii"), turn))
    return result


def _batch(items):
    expected = tuple(map(application.convert, items))
    labels = application.fast(items)
    assert type(labels) is tuple and len(labels) == len(items)
    assert labels == expected
    assert all(type(v) is bytes and 0 < len(v) <= 128 for v in labels)
    assert all(type(v) is bytes for v in expected)


def _examples():
    # The second shelf fits two cartons across, three deep and one high.
    cases = (
        (b"A01-B01-L1 900x600x300 300x300x300", b"A01-B01-L1 6 LWH"),
        (b"A08-B37-L4 900x600x300 300x450x200", b"A08-B37-L4 6 WHL"),
        (b"A32-B64-L4 1200x450x300 480x330x360", b"A32-B64-L4 HOLD"),
        (b"A22-B05-L2 900x600x300 450x300x300", b"A22-B05-L2 4 LWH"),
        (b"A08-B10-L2 1350x450x490 240x150x120", b"A08-B10-L2 66 HWL"),
        (b"A01-B01-L1 900x600x300 300x450x200", b"A01-B01-L1 6 WHL"),
    )
    for item, expected in cases:
        assert _geometry(item) == application.convert(item) == expected
        assert application.fast((item,)) == (expected,)
    rows = tuple(item for item, _ in cases)
    _batch(rows + rows[::-1] + rows[::2])


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    _examples()
    streams = []
    for seed in (1, 2):
        for n in (0, 1, 7, 63, 258, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and rows == application.unique(seed, n)
            assert len(rows) == len(set(rows)) == n
            assert len({row.split(b" ")[0] for row in rows}) == n
            assert all(type(row) is bytes and 1 <= len(row) <= 96
                       and all(32 <= ch <= 126 for ch in row) for row in rows)
            _batch(rows)
        assert all(application.convert(row) == _geometry(row) for row in rows)
        _batch(rows[1::2] + rows[::2])
        streams.append(rows)
    first, second = streams
    assert first != second
    _batch(first[3:4] * 200)
    _batch(first[::7] + second[::-5] + first[::7] + second[::13])
    _batch(second[1:100] + first[2:101])
    print("Hand examples, complete catalogues, permutations and repeats passed.")


if __name__ == "__main__":
    main()
