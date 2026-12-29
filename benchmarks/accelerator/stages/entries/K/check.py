"""Deterministic tests for carton scans and shelf labels."""

from string import ascii_uppercase

import application


def printable(value):
    return (
        type(value) is str and 1 <= len(value) <= 120
        and value.isascii() and value.isprintable()
    )


def verify(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    assert all(map(printable, direct)) and all(map(printable, actual))
    return direct


def examples():
    rows = (
        "00000101|00000000000001",
        "00427102|00000000000002",
        "00427110|00000000000003",
        "99999926|00000000000004",
        "00427102|00000000000005",
    )
    ids = (101, 427102, 427110, 99999926, 427102)
    expected = ("000001-A", "004271-B", "004271-J", "999999-Z", "004271-B")
    assert tuple(map(application.prepare, rows)) == ids
    assert tuple(map(application.finish, ids)) == expected
    assert verify(rows) == expected
    assert verify(()) == ()
    assert verify(rows[1:2] * 39) == (expected[1],) * 39

    # Every edition appears on two designs in opposite order.
    pairs = (
        (f"072351{i:02d}|{i:014d}", f"321004{27 - i:02d}|{26 + i:014d}")
        for i in range(1, 27)
    )
    interleaved = tuple(row for pair in pairs for row in pair)
    answers = verify(interleaved)
    assert answers[::2] == tuple("072351-" + c for c in ascii_uppercase)
    assert answers[1::2] == tuple("321004-" + c for c in reversed(ascii_uppercase))


def generated(seed):
    reference = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
    for n, k in (
        (0, 0), (1, 1), (2, 2), (9, 4), (32, 1), (129, 17),
        (157, 26), (513, 511), (8192, 127), (8192, 8192),
    ):
        items = application.make(seed, n, k)
        assert type(items) is tuple and items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        assert len({row[9:] for row in items}) == n
        codes = tuple(map(application.prepare, items))
        assert len(set(codes)) == k
        assert codes == tuple(reference[i % k] for i in range(n))
        result = verify(items)
        for row, code, text in zip(items, codes, result):
            assert printable(row) and len(row) == 23 and row[8] == "|"
            assert row[:8].isdigit() and row[9:].isdigit()
            assert type(code) is int and code == int(row[:8])
            assert 0 <= code <= 10**15 and 1 <= int(row[:6]) <= 999999
            edition = int(row[6:8])
            assert 1 <= edition <= 26
            assert text == row[:6] + "-" + ascii_uppercase[edition - 1]
        shuffled = items[1::2] + items[::2][::-1]
        assert verify(shuffled) == result[1::2] + result[::2][::-1]


def main():
    name = application.label()
    assert printable(name) and len(name) <= 60 and "|" not in name
    examples()
    for seed in (1, 2):
        generated(seed)
    left = application.make(1, 89, 17)
    right = application.make(2, 89, 23)
    assert left != application.make(2, 89, 17)
    mixed = tuple(item for pair in zip(left, right[::-1]) for item in pair)
    verify(mixed + mixed[::3] + mixed[::-1])
    examples()
    print("Checks passed.")


if __name__ == "__main__":
    main()
