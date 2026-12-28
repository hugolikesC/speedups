"""Differential, ordering and serialization checks for trial.py."""

from itertools import product

import trial


def plain(value, depth=0):
    kind = type(value)
    if kind is tuple:
        assert depth < 12
        for item in value:
            plain(item, depth + 1)
    elif kind is str:
        assert value.isascii()
    elif kind is int:
        assert value.bit_length() <= 256
    else:
        assert kind in (bytes, bool, type(None))


def compare(payload, expected=None):
    before = repr(payload)
    plain(payload)
    assert len(before) < 2**20
    direct = trial.direct(payload)
    if expected is not None:
        assert direct == expected
    assert len(repr(direct)) < 2**20
    for result in (direct, trial.strong(payload), trial.optimized(payload)):
        plain(result)
        assert result == direct
    assert before == repr(payload)
    return result


def examples():
    compare(("geometry", ()), ())
    compare(("geometry", (b"7 4 -2 -1 6 3 3\n", b"")),
            (((7, -1, -2, 4, 6),), ()))
    a, b, c = b"2 3 100 1250\n", b"7 2 80 0\n", b"2 1 99 500\n"
    x, y, z = (2, 300, 38, 262), (7, 160, 0, 160), (2, 99, 5, 94)
    old = compare(("orders", (a + b, b + c, c + a + a, a, a)),
                  ((x, y), (y, z), (z, x, x), (x,), (x,)))
    compare(("search", (b"A North north Lake\n", b"A North East\n")),
            (((b"A", (b"lake", b"north")),), ((b"A", (b"east", b"north")),)))
    compare(("orders", (a, c, b, a + b)), ((x,), (z,), (y,), (x, y)))
    assert old == ((x, y), (y, z), (z, x, x), (x,), (x,))


def transitions():
    # The second row ends with the entire first row, testing boundary checks.
    rows = (b"a x\n", b"za x\n", b"a y\n")
    blocks = [b"".join(seq) for n in range(4) for seq in product(rows, repeat=n)]
    for left in blocks:
        for right in blocks:
            compare(("search", (left, right, left)))
    a, b, c = rows
    compare(("search", (b"a x", b"a xy\n", a + b + c, b + b + c, b + c,
                        b, b"", c * 3, a + c, c * 5, c * 5, a + b + c)))
    return len(blocks) ** 2


def generated():
    names = ("first", "second", "third", "adverse")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first, second = trial.cases(1), trial.cases(2)
    for seed, cases in ((1, first), (2, second)):
        assert type(cases) is dict and tuple(cases) == names
        assert cases == trial.cases(seed)
        for name in names:
            assert first[name] != second[name]
            operation, snapshots = cases[name]
            compare(cases[name])
            compare((operation, snapshots[::-1]))


if __name__ == "__main__":
    examples()
    pairs = transitions()
    generated()
    print("All checks passed, including", pairs, "ordered snapshot pairs.")
