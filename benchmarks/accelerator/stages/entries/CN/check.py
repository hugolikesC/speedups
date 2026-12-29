"""Check layout records, prepared coordinates and ordered band labels."""

import application


def printable(text, limit):
    assert type(text) is str and 1 <= len(text) <= limit
    assert text.isascii() and text.isprintable()


def check_batch(rows):
    values = tuple(map(application.prepare, rows))
    direct = tuple(map(application.finish, values))
    batch = application.fast(rows)
    assert type(batch) is tuple and len(batch) == len(rows)
    for row, value, band, answer in zip(rows, values, direct, batch):
        printable(row, 120)
        token, separator, identifier = row.partition(" ")
        assert separator and identifier and len(token) == 5 and token.isdecimal()
        assert type(value) is int and 0 <= value < 79200 and value == int(token)
        printable(band, 120)
        printable(answer, 120)
        # An eleven-inch page has 22 half-inch strips, numbered 0 through 21.
        strip = value // 3600
        expected = "header" if strip == 0 else "footer" if strip == 21 else "body"
        assert band == answer == expected
    return values


def hand_cases():
    rows = ("75600 D8 P1 B1", "00000 D8 P1 B2", "03599 D8 P1 B3",
            "03600 D8 P1 B4", "75599 D8 P1 B5", "79199 D8 P1 B6")
    assert check_batch(rows) == (75600, 0, 3599, 3600, 75599, 79199)
    assert application.fast(rows) == ("footer", "header", "header", "body", "body", "footer")
    check_batch(rows[::-1] + rows + (rows[0],) * 5)
    check_batch(())


def generated():
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (4097, 1024),
             (8192, 127), (8192, 8192))
    pools = {}
    for seed in (1, 2):
        full = application.make(seed, 8192, 8192)
        pool = check_batch(full)
        assert len(set(pool)) == 8192
        pools[seed] = full
        for n, k in sizes:
            rows = application.make(seed, n, k)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.make(seed, n, k)
            values = check_batch(rows)
            assert len(set(values)) == k
            assert all(value == pool[i % k] for i, value in enumerate(values))
            check_batch(rows[1::2] + rows[::2])
    a, b = pools[1], pools[2]
    assert a != b
    check_batch(a[::3] + b[::-3] + a[:8] * 4 + b[-1:] * 5)


def main():
    name = application.label()
    printable(name, 60)
    assert "|" not in name
    hand_cases()
    generated()
    # Exercise every coordinate in small blocks with an independent suffix.
    for start in range(0, 79200, 3600):
        check_batch(tuple(f"{y:05d} caption" for y in range(start, start + 3600)))
    print("PASS generator, manual boundaries, ordered batches and full coordinate domain")


if __name__ == "__main__":
    main()
