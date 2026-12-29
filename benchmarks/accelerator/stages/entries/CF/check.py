"""Check the manifest, the oriented dimensions and the full storage plan."""

import application as app


def geometry(record):
    source, rest = record.split(b"/")
    rotation, name = rest.split(b" ")
    a, b = source.split(b"x")
    assert len(a) == len(b) == 5 and a.isdigit() and b.isdigit()
    assert rotation in (b"0", b"1", b"2", b"3")
    assert name.startswith(b"frame-") and name[6:].isdigit()
    w, h = int(a), int(b)
    assert 1 <= w <= 65535 and 1 <= h <= 65535
    if rotation in (b"1", b"3"):
        return h, w
    return w, h


def byte_count(w, h):
    # Compute each level from the original dimensions. Round row bytes directly.
    total = 0
    for level in range(max(w, h).bit_length()):
        row = max(1, w >> level) * 4
        padded = row + (-row % 256)
        total += padded * max(1, h >> level)
    return total


def compare(records):
    direct = tuple(map(app.finish, map(app.prepare, records)))
    actual = app.fast(records)
    assert type(actual) is tuple and len(actual) == len(records)
    for value in direct + actual:
        assert type(value) is int and 0 <= value <= 10**15
    assert actual == direct
    return actual


def hand():
    raw = (b"00130x00002/0 frame-0000000000001",
           b"00130x00002/1 frame-0000000000002",
           b"00002x00130/3 frame-0000000000003",
           b"00003x00005/2 frame-0000000000004",
           b"00064x00064/0 frame-0000000000005",
           b"00001x00001/0 frame-0000000000006",
           b"00640x00480/0 frame-0000000000007",
           b"00640x00480/1 frame-0000000000008")
    assert app.prepare(raw[0]) == 130 * 65536 + 2
    assert app.prepare(raw[1]) == 2 * 65536 + 130
    assert app.prepare(raw[2]) == app.prepare(raw[0])
    assert compare(raw) == (3584, 66048, 3584, 2048, 32512, 256, 1673472, 1760768)
    assert compare(()) == ()
    compare(raw * 3 + raw[::-1])


def boundaries():
    sides = (1, 2, 3, 5, 31, 63, 64, 65, 127, 128, 129, 130, 255, 257, 4096, 65535)
    records, sizes = [], []
    for width in sides:
        for height in sides:
            for turn in range(4):
                records.append(b"%05dx%05d/%d frame-%013d" %
                               (width, height, turn, len(records)))
                sizes.append(byte_count(*geometry(records[-1])))
    assert compare(tuple(records)) == tuple(sizes)


def generated(seed):
    pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 7), (129, 17), (255, 254),
                 (8192, 1), (8192, 127), (8192, 8192)):
        records = app.make(seed, n, k)
        assert type(records) is tuple and len(records) == len(set(records)) == n
        assert records == app.make(seed, n, k)
        keys = tuple(map(app.prepare, records))
        assert len(set(keys)) == k
        results = compare(records)
        for i, row in enumerate(records):
            assert type(row) is bytes and 1 <= len(row) <= 120
            assert all(32 <= c <= 126 for c in row)
            width, height = geometry(row)
            key = keys[i]
            assert type(key) is int and 0 <= key <= 10**15
            assert key == pool[i % k] == width * 65536 + height
            assert results[i] == byte_count(width, height)
        compare(records[1::2] + records[::2])
        compare(records[::-1])
    return pool


def check():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60 and "|" not in label
    assert all(32 <= ord(c) <= 126 for c in label)
    hand()
    boundaries()
    first = generated(1)
    second = generated(2)
    assert first != second
    a, b = app.make(1, 57, 3), app.make(2, 57, 42)
    assert a != b
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair)
    compare(mixed + a + mixed[::-1] + b + b)


if __name__ == "__main__":
    check()
