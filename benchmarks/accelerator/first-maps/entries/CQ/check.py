"""Independent field parsing and batch equivalence checks."""

import application


def parse(label):
    assert type(label) is str and label.isascii() and label.isprintable()
    assert len(label) == 15 and label[2] in "-/ "
    family, depot, rack, serial = label.split(label[2])
    assert family.upper() in ("RK", "SP", "TW", "PR", "FK", "HS", "BR", "WB")
    assert (len(depot), len(rack), len(serial)) == (2, 2, 6)
    digits = []
    for char in depot + rack + serial:
        if char in "Oo":
            digits.append("0")
        elif char in "Ii":
            digits.append("1")
        else:
            assert "0" <= char <= "9"
            digits.append(char)
    return (family.upper() + "".join(digits)).encode("ascii")


def verify(items, expected=None):
    scalar = tuple(map(application.convert, items))
    if expected is not None:
        assert scalar == expected
    result = application.fast(items)
    assert type(result) is tuple and result == scalar
    for outputs in (scalar, result):
        assert all(type(v) is bytes and len(v) == 12 for v in outputs)


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title

    hand = ("rk-o7-1i-oo2o54", "WB/20/04/010039", "sp 12 03 004I7O",
            "FK-00-00-000000", "RK-07-11-002054")
    expected = (b"RK0711002054", b"WB2004010039", b"SP1203004170",
                b"FK0000000000", b"RK0711002054")
    verify((), ())
    verify(hand, expected)
    verify(hand * 40, expected * 40)
    verify((hand[0],) * 100, (expected[0],) * 100)

    batches = []
    for seed in (1, 2):
        full = application.unique(seed, 8192)
        for n in (0, 1, 2, 17, 63, 64, 65, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n) == full[:n]
            answers = tuple(map(parse, items))
            assert len(set(answers)) == n
            verify(items, answers)
            verify(items[::-1], answers[::-1])
        batches.append(full)

    a, b = batches
    assert a != b
    verify(a[1::2] + a[::2])
    verify((a[0],) + a[:128] + b[:128])
    verify((b[:23] + a[7:19] + b[2:12]) * 11)
    verify(a[:129] + b[57:311] + a[:129])
    verify(a[::2] + b[1::2])
    print("PASS hand labels, format, uniqueness, determinism, ordering and mixed batches")


if __name__ == "__main__":
    main()
