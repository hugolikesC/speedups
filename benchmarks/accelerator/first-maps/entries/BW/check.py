"""Check directory formats and whole batches against independent expectations."""

import application


def check_batch(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    assert all(type(x) is bytes and len(x) <= 128 for x in result)


def check_labels(seed, n):
    labels = application.unique(seed, n)
    assert type(labels) is tuple and len(labels) == len(set(labels)) == n
    assert labels == application.unique(seed, n)
    for item in labels:
        assert type(item) is bytes and 1 <= len(item) <= 96
        assert all(32 <= c <= 126 for c in item)
        separator = b"/" if b"/" in item else b"_"
        site, block, room = item.split(separator)
        assert len(site) == 3 and site.isalpha()
        assert len(block) == 3 and block[:1] in (b"B", b"b")
        assert block[1:].isdigit() and 1 <= int(block[1:]) <= 32
        assert len(room) == 4 and room.isdigit()
        assert 1 <= int(room[:2]) <= 32 and 1 <= int(room[2:]) <= 64
        expected = b"-".join((site.upper(), b"B" + block[1:], room))
        out = application.convert(item)
        assert type(out) is bytes and out == expected
    check_batch(labels)
    return labels


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand = (b"aaa/b01/0101", b"zoo_B32_3264", b"abc/b09/0512")
    canonical = (b"AAA-B01-0101", b"ZOO-B32-3264", b"ABC-B09-0512")
    assert tuple(map(application.convert, hand)) == canonical
    assert application.fast(hand) == canonical
    check_batch(())
    check_batch(hand[:1])
    check_batch(hand[:1] * 129)
    check_batch(hand + hand[::-1])

    for n in (0, 1, 7, 113, 8192):
        a = check_labels(1, n)
        b = check_labels(2, n)
        if n:
            assert a != b
        check_batch(a[1::2] + a[::2])
        check_batch(b[::-1] + a[:11] + b[-7:] + a[:11])


if __name__ == "__main__":
    main()
