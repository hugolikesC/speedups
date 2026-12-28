"""Compare both implementations with a field-based reading of the records."""

import re

import application


def check(items, hand=None):
    expected = []
    for row in items:
        assert type(row) is str
        assert re.fullmatch(r"[0-9]{4} [0-9]{6} [0-9]{3}[EeCcPp]", row)
        quantity = row.split()[2]
        code = quantity.lstrip("0123456789")
        expected.append("E" if code in "Ee" else "C" if code in "Cc" else "P")
    want = tuple(expected)
    if hand is not None:
        assert want == hand
    direct = tuple(map(application.convert, items))
    result = application.fast(items)
    for answer in (direct, result):
        assert type(answer) is tuple
        assert all(type(value) is str and len(value) == 1 for value in answer)
        assert answer == want
    return result


def main():
    label = application.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    check((), ())
    check(("0017 123456 008c",), ("C",))
    check(("9999 934502 003p", "0000 100401 000E", "0012 247513 011C",
           "0709 130602 241e", "0709 130602 241e"), ("P", "E", "C", "E", "E"))
    for n in (0, 1, 7, 65, 8192):
        a, b = (application.unique(seed, n) for seed in (1, 2))
        for seed, rows in ((1, a), (2, b)):
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.unique(seed, n)
            saved = check(rows)
            assert check(rows[::-1]) == saved[::-1]
            check(rows[1::2] + rows[::2])
            assert saved == application.fast(rows)
        assert n == 0 or a != b
        check(a[:5] + b[::-2] + a[::2] + b[-5:] + a[:5])
    block = application.unique(2, 1)
    check(block * 8192)
    print("PASS hand cases, two seeds through 8192, reordered, mixed and repeated records")


if __name__ == "__main__":
    main()
