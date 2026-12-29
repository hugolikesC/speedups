"""Check manifest generation, orientation and exact export bytes."""

import application as app


def check_batch(rows):
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    result = app.fast(rows)
    assert type(result) is tuple and len(result) == len(rows)
    for actual, expected in zip(result, direct):
        assert type(actual) is type(expected) is bytes
        assert 1 <= len(actual) <= 120 and all(32 <= c <= 126 for c in actual)
        assert actual == expected
    return result


def check_examples():
    cases = (
        (b"0000000001/0001|1920x1080@0", "1920x1080@0",
         b'width="1920" height="1080" class="landscape"'),
        (b"0000000001/0002|1920x1080@1", "1920x1080@1",
         b'width="1080" height="1920" class="portrait"'),
        (b"0000000002/0001|1920x1080@2", "1920x1080@2",
         b'width="1920" height="1080" class="landscape"'),
        (b"0000000002/0002|1920x1080@3", "1920x1080@3",
         b'width="1080" height="1920" class="portrait"'),
        (b"0000000001/0003|768x768@1", "768x768@1",
         b'width="768" height="768" class="square"'),
        (b"0000000002/0003|999x1000@0", "999x1000@0",
         b'width="999" height="1000" class="portrait"'),
        (b"0000000001/0004|999x1000@3", "999x1000@3",
         b'width="1000" height="999" class="landscape"'),
    )
    for raw, profile, attrs in cases:
        assert app.prepare(raw) == profile
        assert app.finish(profile) == attrs
    rows = tuple(case[0] for case in cases)
    assert check_batch(rows) == tuple(case[2] for case in cases)
    check_batch(rows[::-1] + rows + rows[1:3] * 20)


def check_catalog(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, full))
    assert len(set(pool)) == 8192
    sizes = ((0, 0), (1, 1), (11, 4), (32, 1), (129, 17), (515, 64),
             (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in sizes:
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == app.make(seed, n, k)
        profiles = tuple(map(app.prepare, rows))
        assert len(set(profiles)) == k
        for i, (raw, profile) in enumerate(zip(rows, profiles)):
            assert type(raw) is bytes and 1 <= len(raw) <= 120
            assert all(32 <= c <= 126 for c in raw)
            assert type(profile) is str and 1 <= len(profile) <= 120
            assert profile.isascii() and profile.isprintable()
            header, text = raw.split(b"|")
            assert header == b"%010d/%04d" % (seed, i + 1)
            assert profile == text.decode("ascii") == pool[i % k]
            dims, turn = profile.split("@")
            width, height = dims.split("x")
            assert turn in ("0", "1", "2", "3")
            for axis in (width, height):
                assert int(axis) > 0 and str(int(axis)) == axis
        check_batch(rows)
        check_batch(rows[1::2] + rows[::2])
    return full


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    check_examples()
    first, second = check_catalog(1), check_catalog(2)
    assert first != second and app.prepare(first[0]) != app.prepare(second[0])
    mixed = tuple(item for pair in zip(first[::2], second[1::2]) for item in pair)
    saved = check_batch(mixed)
    check_batch(first[:1] * 8192)
    check_batch(mixed[-7:] * 100 + mixed[:333])
    assert check_batch(mixed[::-1]) == saved[::-1]
    assert check_batch(()) == ()
    print("Gallery checks passed")


if __name__ == "__main__":
    main()
