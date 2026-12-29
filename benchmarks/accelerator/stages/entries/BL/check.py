"""Check generation, category decoding and the complete batch renderer."""

import application


def _reference(code):
    # Recover the four printed fields using mixed-radix division.
    upper, surface = divmod(code, 4)
    upper, height = divmod(upper, 64)
    subject, width = divmod(upper, 64)
    section = ("Abstracts", "Cityscapes", "Landscapes", "Patterns")[subject]
    paper = ("Matte", "Gloss", "Satin", "Lustre")[surface]
    return "%s > %d x %d cm > %s" % (section, width + 10, height + 10, paper)


def _check_batch(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(value) is str for value in actual)
    assert all(type(value) is str and value.isascii() and value.isprintable()
               and 1 <= len(value) <= 120 for value in direct)
    assert actual == direct
    return actual


def _hand():
    # Two different serials in category 0x948D must give the same breadcrumb.
    rows = (
        (0, 0, "Abstracts > 10 x 10 cm > Matte"),
        (0x2A948D, 38029, "Landscapes > 30 x 45 cm > Gloss"),
        (0x2B9402, 37890, "Landscapes > 30 x 10 cm > Satin"),
        (0x2C008D, 141, "Abstracts > 10 x 45 cm > Gloss"),
        (0x2D948D, 38029, "Landscapes > 30 x 45 cm > Gloss"),
        (0xFFFFFFFFFFFF, 65535, "Patterns > 73 x 73 cm > Lustre"),
        (10**15, 32768, "Landscapes > 10 x 10 cm > Matte"),
    )
    for item, code, path in rows:
        assert application.prepare(item) == code
        assert application.finish(code) == path
    assert _check_batch(tuple(row[0] for row in rows)) == tuple(row[2] for row in rows)
    assert _check_batch(()) == ()


def _generated(seed):
    pool = application.make(seed, 8192, 8192)
    canonical = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (513, 11), (8192, 1), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == application.make(seed, n, k)
        assert all(type(item) is int and 0 <= item < 2**48 for item in items)
        assert len(set(items)) == n
        assert len({item // 65536 for item in items}) == n
        codes = tuple(map(application.prepare, items))
        assert all(type(code) is int and 0 <= code < 65536 for code in codes)
        assert len(set(codes)) == k
        assert all(code == canonical[i % k] for i, code in enumerate(codes))
        _check_batch(items)
        _check_batch(items[1::2] + items[::2])
    return pool


def _all_categories():
    # Cover every pair of fragment indices, independently of make.
    for start in range(0, 65536, 8192):
        codes = range(start, start + 8192)
        items = tuple((2**32 - 1 - code) * 65536 + code for code in codes)
        assert tuple(map(application.prepare, items)) == tuple(codes)
        assert _check_batch(items) == tuple(map(_reference, codes))


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    _hand()
    first, second = _generated(1), _generated(2)
    assert first != second
    assert application.prepare(first[0]) != application.prepare(second[0])
    _check_batch(first[::5] + second[::-7] + first[::5])
    _check_batch((second[-1], first[0], second[-1]) * 43)
    _check_batch((first[-1],) * 8192)
    _all_categories()


if __name__ == "__main__":
    main()
