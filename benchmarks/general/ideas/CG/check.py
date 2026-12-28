"""Differential checks and a finite search for unsafe output keys."""

from itertools import product

from experiment import ALPHABET, Counts, direct, examples, expand, prepare, reference, staged


def compare(data, tables, drop):
    expected = reference(data, tables, drop)
    build, a, b, c = Counts(), Counts(), Counts(), Counts()
    plan = prepare(tables, drop, build)
    assert direct(data, tables, drop, a) == expected
    assert staged(data, tables, drop, b) == expected
    saved = plan.apply(data, c)
    assert saved == expected
    cold, once = Counts(), Counts()
    assert expand(data, tables, drop, cold, once) == expected
    n, m, k = len(data), len(expected[0]), len(tables)
    if n <= 256 * k:
        assert not cold.calls and once == b
    else:
        assert cold == build and once == c
    if plan.key is not None:
        assert build.movement() >= 512 * k
        assert not c.scratch
    if m and k > 1 and drop:
        assert a.movement() == k * (n + m)
        assert b.movement() == n + (2 * k + 1) * m
        assert b.scratch == m
        if plan.key is not None:
            assert c.movement() == n + (2 * k - 1) * m
            assert c.movement() <= min(a.movement(), b.movement())
        else:
            assert c == b
            assert c.movement() * k <= (k + 1) * a.movement()
    assert plan.apply(data[::-1]) == tuple(column[::-1] for column in expected)
    assert saved == expected
    return plan.key


def exhaustive():
    # All triples of binary fields over four kept codes. Output 7 is deleted
    # in the input domain. A second deletion on a derived column is incorrect.
    live = (0, 1, 2, 255)
    drop = bytes(x for x in ALPHABET if x not in live)
    data = bytes((255, 7, 2, 1, 0, 255, 0, 3))
    options = []
    for values in product((0, 7), repeat=4):
        t = bytearray(256)
        for x, value in zip(live, values):
            t[x] = value
        options.append(bytes(t))
    accepted = 0
    for tables in product(options, repeat=3):
        valid = {j for j, t in enumerate(tables)
                 if all(t[x] != t[y] or all(u[x] == u[y] for u in tables)
                        for x in live for y in live)}
        key = compare(data, tables, drop)
        assert key in valid if valid else key is None
        accepted += key is not None
    print("Binary triples checked", len(options) ** 3, "accepted", accepted)


def main():
    for _, data, tables, drop in examples():
        compare(data, tables, drop)
    t = (ALPHABET[::-1], ALPHABET)
    for data in (b"", bytes(40), ALPHABET * 3):
        for drop in (b"", ALPHABET, ALPHABET[::-1], bytes(256), b"\0\xff"):
            compare(data, t, drop)
            compare(data, t[:1], drop)
    for n in (511, 512, 513):
        compare((b"\xff\0" * 257)[:n], t, b"\0")

    # The first field distinguishes 254 values but merges 253 and 254.
    # A conflicting value in the last surviving row defeats the naive key.
    first = bytes(range(254)) + bytes((253, 0))
    second = bytes(254) + bytes((1, 0))
    data = bytes((253, 254, 255))
    assert compare(data, (first, second), b"\xff") is None
    assert reference(data, (first, second), b"\xff") == (b"\xfd\xfd", b"\0\1")
    assert compare(data, (first, second), b"\xfe\xff") == 0
    exhaustive()
    print("All checks passed.")


if __name__ == "__main__":
    main()
