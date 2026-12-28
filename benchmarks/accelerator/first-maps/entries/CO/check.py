"""Check the archive format and compare both paths with a delimiter parser."""

import application as app


def parse(name):
    assert type(name) is bytes and 1 <= len(name) <= 96
    assert all(32 <= byte <= 126 for byte in name)
    stem, extension = name.rsplit(b".", 1)
    prefix, accession, view = stem.split(b"-")
    assert prefix == b"MX" and extension == b"tif"
    assert len(accession) >= 6 and accession.isdigit() and int(accession) > 0
    assert len(view) == 1 and view in b"FBLRTD"
    return view


def check_batch(items):
    expected = tuple(map(parse, items))
    direct = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple
    assert all(type(x) is bytes for x in direct)
    assert all(type(x) is bytes for x in actual)
    assert actual == direct == expected


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    for seed in (1, 2):
        for n in (0, 1, 2, 5, 6, 7, 51, 127, 8192):
            items = app.unique(seed, n)
            assert type(items) is tuple and items == app.unique(seed, n)
            assert len(items) == len(set(items)) == n
            check_batch(items)

    a = app.unique(1, 8192)
    b = app.unique(2, 8192)
    assert a != b
    assert a[0] == b"MX-000001-F.tif" and app.convert(a[0]) == b"F"
    assert a[3] == b"MX-000001-R.tif" and app.convert(a[3]) == b"R"
    assert b[0] == b"MX-001320-D.tif" and app.convert(b[0]) == b"D"
    assert app.fast((b[0], a[6], a[3], b[0])) == (b"D", b"F", b"R", b"D")

    check_batch(())
    check_batch(a[::-1])
    check_batch(b[1::2] + b[::2])
    check_batch((a[11],) * 8192)
    check_batch((a[0], b[5], a[0], a[3], b[-1]) * 127)
    check_batch(a[::3] + b[::-5] + a[::7] + b[:11])
    check_batch((b"MX-123456789-L.tif", b"MX-1000000-T.tif"))
    print("Archive checks passed")


if __name__ == "__main__":
    main()
