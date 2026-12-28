"""Check marker syntax, exact sample rounding and batch equivalence."""

import application


def _expected(item):
    assert type(item) is str and item.isascii() and item.isprintable()
    assert len(item) == 20 and item[2:9:3] == ":::"
    assert item[11] == "@" and item[14] == "/"
    fields = item[:2], item[3:5], item[6:8], item[9:11], item[12:14], item[15:]
    assert all(part.isdecimal() for part in fields)
    hour, minute, second, frame, fps, rate = map(int, fields)
    assert fps in (24, 25, 30) and rate in (44100, 48000, 96000)
    assert hour < 24 and minute < 60 and second < 60 and frame < fps
    samples, remainder = divmod(frame * rate, fps)
    if 2 * remainder >= fps:
        samples += 1
    return samples + rate * (3600 * hour + 60 * minute + second)


def _compare(items):
    expected = tuple(map(_expected, items))
    for result in (tuple(map(application.convert, items)), application.fast(items)):
        assert type(result) is tuple and result == expected
        assert all(type(value) is int and 0 <= value < 2**62 for value in result)


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    hand = (
        ("00:00:00:00@24/44100", 0),
        ("00:00:00:01@24/44100", 1838),
        ("00:00:00:02@24/44100", 3675),
        ("00:00:59:24@25/48000", 2878080),
        ("00:01:00:00@25/48000", 2880000),
        ("01:02:03:12@24/48000", 178728000),
        ("01:02:03:12@24/44100", 164206350),
        ("01:02:03:12@30/48000", 178723200),
        ("23:59:59:29@30/96000", 8294396800),
    )
    markers = tuple(x for x, _ in hand)
    assert application.fast(markers) == tuple(v for _, v in hand)
    _compare(markers)
    _compare(markers * 3)
    _compare(())
    _compare((markers[1],) * 41)

    for seed in (1, 2):
        for n in (0, 1, 2, 7, 8, 31, 127, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert application.unique(seed, n) == items
            _compare(items)
        _compare(items[::2] + items[1::2][::-1])

    left = application.unique(1, 83)
    right = application.unique(2, 83)
    assert left != right
    mixed = tuple(x for pair in zip(left, right[::-1]) for x in pair)
    _compare(mixed)
    _compare(mixed + markers + mixed[::-1])
    _compare(mixed * 4)
    _compare(markers[::-1])


if __name__ == "__main__":
    main()
