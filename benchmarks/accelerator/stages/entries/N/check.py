"""Independent checks for the roll ticket format and both render paths."""

import application


def _text(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def _compare(items, expected=None):
    result = application.fast(items)
    direct = tuple(map(application.finish, map(application.prepare, items)))
    assert type(result) is tuple and result == direct
    if expected is not None:
        assert result == expected
    for row in result:
        _text(row)


def _hand():
    rows = (
        "00000000000001|0100x0075|Ocean matte vinyl",
        "00000000000002|0100x0075|Teal gloss vinyl",
        "00000000000003|0040x0100|Stencil film",
        "00000000000004|1250x1012|Stencil film",
        "00000000000005|0001x0001|Fine tape",
        "00000000000006|0100x0075|Ocean matte vinyl",
    )
    assert application.prepare(rows[0]) == "0100x0075|Ocean matte vinyl"
    labels = (
        "OCEAN MATTE VINYL / 100 mm x 0.75 m",
        "TEAL GLOSS VINYL / 100 mm x 0.75 m",
        "STENCIL FILM / 40 mm x 1.00 m",
        "STENCIL FILM / 1250 mm x 10.12 m",
        "FINE TAPE / 1 mm x 0.01 m",
        "OCEAN MATTE VINYL / 100 mm x 0.75 m",
    )
    _compare(rows, labels)
    _compare(rows[::-1] + rows[:2], labels[::-1] + labels[:2])
    _compare((rows[1],) * 8, (labels[1],) * 8)
    _compare((), ())


def _pool(seed):
    base = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, base))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (37, 36), (129, 17),
                 (257, 65), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        keys = tuple(map(application.prepare, items))
        assert len(set(keys)) == k
        assert keys == tuple(pool[i % k] for i in range(n))
        for item, key in zip(items, keys):
            _text(item)
            _text(key)
            ticket, body = item.split("|", 1)
            assert len(ticket) == 14 and ticket.isdigit() and body == key
            size, name = body.split("|")
            width, length = size.split("x")
            assert len(width) == len(length) == 4 and name
            rendered = application.finish(key)
            _text(rendered)
            # Generated lengths are multiples of a quarter metre.
            expected = "%s / %d mm x %.2f m" % (name.upper(), int(width), int(length) / 100)
            assert rendered == expected
        _compare(items)
        _compare(items[1::2] + items[::2])
    return base


def check():
    name = application.label()
    _text(name)
    assert len(name) <= 60 and "|" not in name
    _hand()
    a, b = _pool(1), _pool(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    _compare(a[::17] + b[::-13] + a[::17] + b[:5])


if __name__ == "__main__":
    check()
