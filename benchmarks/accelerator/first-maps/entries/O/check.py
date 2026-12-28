"""Check the fixed-width export, exact ordering and minimal case quantities."""

import application


def check_rows(rows, expected=None):
    scalar = tuple(map(application.convert, rows))
    actual = application.fast(rows)
    assert type(actual) is tuple and len(actual) == len(rows)
    assert all(type(value) is int for value in scalar)
    assert all(type(value) is int and 0 <= value < 2**62 for value in actual)
    assert actual == scalar
    if expected is not None:
        assert actual == expected
    for row, units in zip(rows, actual):
        # The answer must suffice, and buying one case less must not.
        stock, allocated, due, target, size = map(int, row.split(b",")[1:])
        need = max(0, allocated + target - due - stock)
        assert units % size == 0
        assert units - size < need <= units


def check_generated(seed):
    rows = application.unique(seed, 8192)
    assert type(rows) is tuple and len(rows) == len(set(rows)) == 8192
    assert rows == application.unique(seed, 8192)
    for row in rows:
        assert type(row) is bytes and 1 <= len(row) <= 96
        assert all(32 <= byte <= 126 for byte in row)
        code, *columns = row.split(b",")
        assert code and tuple(map(len, columns)) == (4, 4, 4, 4, 2)
        assert all(column.isdigit() for column in columns)
        assert 1 <= int(columns[-1]) <= 99
    check_rows(rows)
    for n in (0, 1, 7, 63, 64, 65, 173):
        batch = application.unique(seed, n)
        assert type(batch) is tuple and batch == rows[:n]
        check_rows(batch[::-1])
    return rows


def main():
    label = application.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    check_rows((), ())
    hand = (
        b"A,0120,0050,0024,0100,12",   # 94 available, six short, one case
        b"B,0040,0010,0006,0036,12",   # exactly covered
        b"C,9999,0000,9999,0000,99",   # largest surplus
        b"D,0000,0000,0000,0001,01",
        b"E,9999,9999,0000,9999,24",
        b"F,0000,9999,0000,9999,98",   # largest shortage
        b"G,0010,0010,0030,0029,05",   # one spare unit
        b"A,0003,0001,0001,0100,06",   # revised counts for the first code
    )
    check_rows(hand, (12, 0, 0, 1, 10008, 20090, 0, 102))
    check_rows((hand[0],) * 100, (12,) * 100)
    check_rows(hand * 37 + hand[::-1])
    first = check_generated(1)
    second = check_generated(2)
    assert set(first).isdisjoint(second)
    check_rows(first[1::2] + first[::2])
    mixed = tuple(row for pair in zip(first[:253], second[100:353]) for row in pair)
    check_rows(mixed + mixed[:1])
    check_rows((mixed[0],) * 16 + mixed + mixed[::-1] + hand)
    check_rows(mixed[:9] * 100 + second[500:503])
    print("Generation, order, type and whole-case quantity checks passed.")


if __name__ == "__main__":
    main()
