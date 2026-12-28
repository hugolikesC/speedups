"""Independent route ordering and exact carton label checks."""

import application


def check(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for label, reference in zip(actual, expected):
        assert type(label) is type(reference) is bytes
        assert len(label) == 17
    return actual


def route(item):
    hall, aisle, bay, tier = item[:9].upper().split(b"-")
    distance = int(bay)
    if aisle in b"BDFHJLNPRTVXZ":
        distance = -distance
    return hall, aisle, distance, tier, int(item[10:])


def generated(seed, n):
    items = application.unique(seed, n)
    assert type(items) is tuple and len(items) == n
    assert len(set(items)) == n and items == application.unique(seed, n)
    assert len({item[10:] for item in items}) == n
    for item in items:
        assert type(item) is bytes and len(item) == 20
        assert all(32 <= code <= 126 for code in item)
        assert item[1] == item[3] == item[7] == 45 and item[9] == 47
        assert bytes((item[0], item[2], item[8])).isalpha()
        assert item[4:7].isdigit() and 1 <= int(item[4:7]) <= 998
        assert item[10:].isdigit()
    labels = check(items)
    by_address = sorted(range(n), key=lambda i: route(items[i]))
    assert sorted(range(n), key=labels.__getitem__) == by_address
    return items


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60 and "|" not in title
    assert title.isascii() and title.isprintable()
    examples = (
        b"N-A-001-A/0000000001",
        b"s-b-037-d/9876543210",
        b"E-T-998-f/0123456789",
        b"W-C-009-D/0000000031",
        b"n-d-090-a/0000000050",
    )
    expected = (
        b"NA001A/0000000001",
        b"SB962D/9876543210",
        b"ET001F/0123456789",
        b"WC009D/0000000031",
        b"ND909A/0000000050",
    )
    assert check(examples) == expected
    assert check(()) == ()
    check(examples[:1] * 100)
    check(examples[:3] * 11)
    check(examples + examples[::-1] + examples)
    check((examples[1].upper(),) + examples)
    for n in (0, 1, 2, 3, 4, 19, 65, 8192):
        left = generated(1, n)
        right = generated(2, n)
        if n:
            assert left != right
    check(tuple(left[(37 * i) % len(left)] for i in range(len(left))))
    check(right[::-1])
    check(left[::2] + right[1::2])
    check((left[:9] + right[-7:]) * 64)


if __name__ == "__main__":
    main()
    print("All checks passed")
