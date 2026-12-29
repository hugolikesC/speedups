"""Check the carton stream, printed rows and exact inch rounding."""

from fractions import Fraction

import application


def printable(value, size):
    return type(value) is bytes and len(value) == size and all(32 <= c <= 126 for c in value)


def compare(items):
    codes = tuple(map(application.prepare, items))
    assert all(printable(code, 9) and code.isdigit() for code in codes)
    expected = tuple(map(application.finish, codes))
    got = application.fast(items)
    assert type(got) is tuple and got == expected
    assert all(printable(card, 80) for card in expected)
    assert all(type(card) is bytes and card[31:40] == code for card, code in zip(got, codes))
    return codes


def hand():
    item = 31_902_506_000_042
    label = (b"Blue satin ribbon              031902506"
             b"19 mm ~ 3/4 in          6 x 25 m = 150 m")
    assert application.prepare(item) == b"031902506"
    assert application.finish(b"031902506") == label
    assert application.fast((item, item + 1)) == (label, label)

    cases = (
        (b"172510012", b"Silver cotton ribbon", b"25 mm ~ 1 in", b"12 x 100 m = 1200 m"),
        (b"903800501", b"White jacquard ribbon", b"38 mm ~ 1 1/2 in", b"1 x 5 m = 5 m"),
        (b"999999999", b"Rust jacquard ribbon", b"99 mm ~ 3 7/8 in", b"99 x 999 m = 98901 m"),
        (b"000100101", b"White satin ribbon", b"1 mm ~ 1/16 in", b"1 x 1 m = 1 m"),
    )
    for code, title, size, amount in cases:
        raw = 1000000 * int(code) + 999999
        expected = title.ljust(31) + code + size.ljust(20) + amount.rjust(20)
        assert application.prepare(raw) == code
        assert application.finish(code) == expected
        assert application.fast((raw,)) == (expected,)


def width_check():
    # Include valid catalogue extensions outside the synthetic width selection.
    items = tuple((width * 100000 + 1703) * 1000000 for width in range(1, 100))
    compare(items)
    for width, card in enumerate(application.fast(items), 1):
        words = card[40:60].split()
        assert words[:3] == [str(width).encode("ascii"), b"mm", b"~"]
        assert words[-1] == b"in"
        parts = [Fraction(word.decode("ascii")) for word in words[3:-1]]
        assert abs(sum(parts) - Fraction(5 * width, 127)) < Fraction(1, 32)
        assert all(16 % part.denominator == 0 for part in parts)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    width_check()
    for seed in (1, 2):
        reference = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                     (8192, 127), (8192, 8192)):
            items = application.make(seed, n, k)
            assert type(items) is tuple and items == application.make(seed, n, k)
            assert len(items) == len(set(items)) == n
            assert all(type(item) is int and 0 <= item <= 10**15 for item in items)
            codes = compare(items)
            assert len(set(codes)) == k
            assert all(code == reference[i % k] for i, code in enumerate(codes))
            assert all(int(code) == item // 1000000 for item, code in zip(items, codes))
    a = application.make(1, 8192, 127)
    b = application.make(2, 8192, 127)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    compare(a[1::2] + a[::2])
    compare(b[::-29] + a[::31] + a[:4] * 9 + b[-2:] * 8)
    print("All ribbon label checks passed.")


if __name__ == "__main__":
    main()
