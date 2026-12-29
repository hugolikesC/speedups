"""Exercise each stage, including the full column range and offset boundaries."""

import application as app


def check_label(item, address, label):
    assert type(item) is int and 0 <= item < 2**48 <= 10**15
    assert type(address) is bytes and 1 <= len(address) <= 120
    assert type(label) is str and 1 <= len(label) <= 120
    assert label.isascii() and label.isprintable()

    # Decode the drawing record by division and invert the A1 notation.
    cell = item // (128 * 128)
    row, col = divmod(cell, 16384)
    assert address == f"R{row + 1}C{col + 1}".encode("ascii")
    x = 0
    end = 0
    for char in label:
        if not "A" <= char <= "Z":
            break
        x = x * 26 + ord(char) - 64
        end += 1
    assert x == col + 1 and label[end:] == str(row + 1)


def check_batch(items):
    addresses = tuple(map(app.prepare, items))
    expected = tuple(map(app.finish, addresses))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(name) is str for name in actual)
    for raw, address, name in zip(items, addresses, expected):
        check_label(raw, address, name)
    return addresses


def hand_cases():
    known = (
        (0, b"R1C1", "A1"),
        (16383, b"R1C1", "A1"),
        (16384, b"R1C2", "B1"),
        (25 << 14, b"R1C26", "Z1"),
        (425984, b"R1C27", "AA1"),
        ((41 << 28) + (27 << 14) + 257, b"R42C28", "AB42"),
        (51 << 14, b"R1C52", "AZ1"),
        (52 << 14, b"R1C53", "BA1"),
        (701 << 14, b"R1C702", "ZZ1"),
        (702 << 14, b"R1C703", "AAA1"),
        (2**28 - 1, b"R1C16384", "XFD1"),
        (2**28, b"R2C1", "A2"),
        (2**48 - 1, b"R1048576C16384", "XFD1048576"),
    )
    for raw, address, name in known:
        assert app.prepare(raw) == address
        assert app.finish(address) == name
    items = tuple(row[0] for row in known)
    assert app.fast(items) == tuple(row[2] for row in known)
    check_batch(items + items[::-1] + items)


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand_cases()
    sizes = ((0, 0), (1, 1), (32, 1), (65, 16), (129, 17), (257, 129),
             (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    groups = []
    for seed in (1, 2):
        pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
        for n, k in sizes:
            items = app.make(seed, n, k)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == app.make(seed, n, k)
            addresses = check_batch(items)
            assert len(set(addresses)) == k
            assert addresses == tuple(pool[i % k] for i in range(n))
            check_batch(items[1::2] + items[::2][::-1])
        groups.append(app.make(seed, 129, 17))
    left, right = groups
    assert left != right
    check_batch(tuple(x for pair in zip(left, right) for x in pair) + right + left)

    # Distinct rows and columns in each batch, spanning all column letters.
    for base in (0, 8192):
        check_batch(tuple(((x * 65537 % 1048576) << 28) + (x << 14) + 127
                          for x in range(base, base + 8192)))
    print("Passed anchor, address, label and batch checks.")


if __name__ == "__main__":
    main()
