"""Check shelf labels and the complete ordered sequence of cart letters."""

import application


def cart(mark):
    assert type(mark) is str and mark.isascii() and mark.isprintable()
    zone_bay, shelf, slot = mark.split("-")
    assert (len(zone_bay), len(shelf), len(slot)) == (3, 2, 2)
    for digits, limit in ((zone_bay[1:], 64), (shelf, 8), (slot, 64)):
        assert digits.isdigit() and 1 <= int(digits) <= limit
    code = ord(zone_bay[0])
    if ord("a") <= code <= ord("p"):
        code -= ord("a") - ord("A")
    assert ord("A") <= code <= ord("P")
    return chr(code)


def compare(marks):
    actual = application.fast(marks)
    single = tuple(map(application.convert, marks))
    assert type(actual) is tuple
    assert all(type(value) is str for value in actual)
    assert all(type(value) is str for value in single)
    assert actual == single == tuple(map(cart, marks))


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand = ("a01-01-01", "P64-08-64", "f03-04-12", "A10-08-02", "f03-04-12")
    expected = ("A", "P", "F", "A", "F")
    assert tuple(map(application.convert, hand)) == expected
    assert application.fast(hand) == expected
    compare(hand)
    compare(())
    for n in (0, 1, 2, 17, 129, 8192):
        for seed in (1, 2):
            marks = application.unique(seed, n)
            assert type(marks) is tuple and len(marks) == n
            assert len(set(marks)) == len(set(map(str.upper, marks))) == n
            assert marks == application.unique(seed, n)
            compare(marks)
        a = application.unique(1, n)
        b = application.unique(2, n)
        if n:
            assert a != b
    compare(a[::-1])
    compare(b[1::2] + b[::2])
    compare(a[:1] * 1024)
    compare(a[::7] + b[::-9] + a[::7] + b[-10:])


if __name__ == "__main__":
    main()
