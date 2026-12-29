"""Independent geometry, record generation and batch checks."""

import application


def fit(span, tile, gap):
    count = 0
    while span >= tile:
        count += 1
        span -= tile + gap
    return count


def count_slots(record):
    ident, *numbers = record.split()
    job, page = ident.split("-")
    assert len(job) == 10 and job.isdigit()
    assert len(page) == 4 and page.isdigit()
    assert all(len(s) == 3 and s.isdigit() for s in numbers)
    w, tw, dx, h, th, dy = map(int, numbers)
    assert tw > 0 and th > 0
    return fit(w, tw, dx) * fit(h, th, dy)


def compare(records, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, records)))
    actual = application.fast(records)
    assert type(actual) is tuple and actual == direct
    for batch in (actual, direct):
        assert all(type(v) is int and 0 <= v <= 10**15 for v in batch)
    if expected is not None:
        assert direct == expected


def hand():
    records = (
        "0000000001-0001 468 108 012 648 144 018",
        "0000000001-0002 467 108 012 648 144 018",
        "0000000001-0003 468 108 012 629 144 018",
        "0000000001-0004 648 144 018 468 108 012",
        "0000000001-0005 250 250 008 126 042 000",
        "0000000001-0006 107 108 012 648 144 018",
        "0000000001-0007 504 090 012 504 090 012",
        "0000000001-0008 999 001 000 999 001 000",
    )
    assert application.prepare(records[0]) == "468 108 012 648 144 018"
    # Four columns consume 432 points of images and 36 points of gaps.
    expected = (16, 12, 12, 16, 3, 0, 25, 998001)
    compare(records, expected)
    compare(records[::-1] * 2, expected[::-1] * 2)
    compare((), ())


def generated(seed):
    canonical = {}
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (511, 7), (8192, 127), (8192, 8192)):
        records = application.make(seed, n, k)
        assert type(records) is tuple and len(records) == len(set(records)) == n
        assert records == application.make(seed, n, k)
        layouts = tuple(map(application.prepare, records))
        assert len(set(layouts)) == k
        for i, (record, layout) in enumerate(zip(records, layouts)):
            for text in (record, layout):
                assert type(text) is str and 1 <= len(text) <= 120
                assert text.isascii() and text.isprintable()
            assert layout == record.split(" ", 1)[1]
            assert canonical.setdefault(i % k, layout) == layout
        expected = tuple(map(count_slots, records))
        compare(records, expected)
        compare(records[::-1], expected[::-1])
        compare(records[::2] + records[1::2], expected[::2] + expected[1::2])
    return records


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    hand()
    a, b = generated(1), generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    mixed = a[::4] + b[::-4] + a[55:72] * 3 + b[:1] * 9
    compare(mixed, tuple(map(count_slots, mixed)))
    print("PASS manual layouts, independent placement, types, residues and batch equivalence")


if __name__ == "__main__":
    main()
