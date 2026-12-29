"""Check proof records against an independent drawing of the four sheets."""

import application as app


def layout():
    # Each row gives the left and right panels on the front, then the back.
    sheets = (
        ((16, 1), (2, 15)),
        ((14, 3), (4, 13)),
        ((12, 5), (6, 11)),
        ((10, 7), (8, 9)),
    )
    tails = {}
    for sheet, faces in enumerate(sheets, 1):
        for side, panels in zip((b"front", b"back"), faces):
            for panel, page in zip((b"left", b"right"), panels):
                tails[page] = b"/%d/%s/%s" % (sheet, side, panel)
    assert set(tails) == set(range(1, 17))
    return tails


def check_batch(records, tails):
    direct = tuple(map(app.finish, map(app.prepare, records)))
    result = app.fast(records)
    assert type(result) is tuple and result == direct
    for record, plain, fast in zip(records, direct, result):
        assert type(plain) is type(fast) is bytes
        assert 1 <= len(plain) <= 120 and all(32 <= x <= 126 for x in plain)
        assert plain == record[:4] + tails[int(record[4:6])]


def check_examples(tails):
    examples = (
        (b"012304 M0000000001-0035", 12304, b"0123/2/back/left"),
        (b"000101 M0000000001-0001", 101, b"0001/1/front/right"),
        (b"999916 M0000000002-0001", 999916, b"9999/1/front/left"),
        (b"050009 M0000000002-0002", 50009, b"0500/4/back/right"),
        (b"000104 M0000000001-0004", 104, b"0001/2/back/left"),
    )
    for record, key, answer in examples:
        assert app.prepare(record) == key
        assert app.finish(key) == answer
    batch = tuple(record for record, _, _ in examples)
    assert app.fast(batch) == tuple(answer for _, _, answer in examples)
    check_batch(batch + batch[::-1], tails)


def check_generator(seed, tails):
    pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    for n, k in ((0, 0), (1, 1), (32, 1), (16, 16), (19, 5), (35, 16),
                 (129, 17), (257, 31), (8192, 127), (8192, 8191), (8192, 8192)):
        records = app.make(seed, n, k)
        assert type(records) is tuple and records == app.make(seed, n, k)
        assert len(records) == len(set(records)) == n
        assert len({record[7:] for record in records}) == n
        keys = tuple(map(app.prepare, records))
        assert len(set(keys)) == k
        for i, (record, key) in enumerate(zip(records, keys)):
            assert type(record) is bytes and 1 <= len(record) <= 120
            assert all(32 <= x <= 126 for x in record)
            assert record[:6].isdigit() and record[6:8] == b" M"
            section, page = int(record[:4]), int(record[4:6])
            assert 1 <= section <= 9999 and 1 <= page <= 16
            assert type(key) is int and 0 <= key <= 10**15
            assert key == 100 * section + page == pool[i % k]
        check_batch(records, tails)


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    tails = layout()
    check_examples(tails)
    for seed in (1, 2):
        check_generator(seed, tails)
    a = app.make(1, 8192, 8192)
    b = app.make(2, 8192, 127)
    assert a[0] != b[0] and app.prepare(a[0]) != app.prepare(b[0])
    assert app.prepare(b[36]) == 999916
    assert app.prepare(a[0]) == app.prepare(b[37]) == 101 and a[0] != b[37]
    check_batch(a[::-1], tails)
    check_batch(b[1::2] + b[::2], tails)
    check_batch((b[37], a[0], b[37], b[16]) * 256, tails)
    check_batch(b[::3] + a[::-5] + b[:33] + a[::7], tails)
    check_batch((a[-1],) * 8192, tails)
    print("Proof placement checks passed")


if __name__ == "__main__":
    main()
