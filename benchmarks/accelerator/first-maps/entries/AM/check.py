"""Check clip generation, individual search keys and ordered batch output."""

import application


def reference(label):
    return bytes(32 if c in (45, 95) else c + 32 if 65 <= c <= 90 else c
                 for c in label)


def check_batch(items):
    actual = application.fast(items)
    assert type(actual) is tuple
    assert all(type(value) is bytes and len(value) <= 128 for value in actual)
    assert actual == tuple(map(application.convert, items))


def check_project(seed):
    labels = application.unique(seed, 8192)
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 8192
    assert labels == application.unique(seed, 8192)
    for label in labels:
        assert type(label) is bytes and 1 <= len(label) <= 96
        assert all(32 <= c <= 126 for c in label)
        key = application.convert(label)
        assert type(key) is bytes and key == reference(label)
    for size in (0, 1, 7, 8, 63, 64, 65, 291):
        part = application.unique(seed, size)
        assert type(part) is tuple and part == labels[:size]
        check_batch(part)
    check_batch(labels)
    check_batch(labels[::-1])
    return labels


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60 and "|" not in title
    assert all(32 <= ord(c) <= 126 for c in title)
    examples = (
        (b"P0001_Paper-Rustle_Close_R001-T01", b"p0001 paper rustle close r001 t01"),
        (b"P0002_Boots-Gravel_ROOM_R001-T01", b"p0002 boots gravel room r001 t01"),
        (b"FX__A-B.C-09", b"fx  a b.c 09"),
    )
    for source, expected in examples:
        assert application.convert(source) == expected
        assert application.fast((source,) * 8) == (expected,) * 8
    a, b = check_project(1), check_project(2)
    assert a[0] == examples[0][0] and b[0] == examples[1][0]
    assert not set(a).intersection(b)
    mixed = a[::211] + b[::-197]
    check_batch(mixed[1::2] + mixed[::2])
    check_batch((a[0],) * 128)
    check_batch((b[15], a[1], b[15], a[4]) * 60)
    check_batch((a[0],) * 16 + mixed)
    check_batch(mixed + (b[1],) * 128)
    check_batch((bytes(range(32, 127)),) + mixed)
    print("Passed both 8192-label projects, short batches, permutations and repeats.")


if __name__ == "__main__":
    main()
