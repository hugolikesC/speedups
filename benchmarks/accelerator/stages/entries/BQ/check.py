"""Check catalog generation, breadcrumb semantics and batch equivalence."""

import application


def printable(value, expected_type):
    assert type(value) is expected_type
    assert 1 <= len(value) <= 120
    if expected_type is bytes:
        assert all(32 <= char <= 126 for char in value)
    else:
        assert value.isascii() and value.isprintable()


def reference(item):
    """Interpret the fields and individual words independently."""
    printable(item, bytes)
    stock, marker, data = item.partition(b"|")
    assert marker == b"|" and len(stock) == 13 and stock.isdigit()
    path = data.decode("ascii")
    parts = path.split("/")
    assert len(parts) == 4
    levels = []
    for part in parts:
        words = part.split("-")
        assert all(word.isalpha() and word.islower() for word in words)
        levels.append(" ".join("&" if word == "and" else word.capitalize()
                               for word in words))
    return path, " > ".join(levels)


def check_batch(rows):
    direct = tuple(map(application.finish, map(application.prepare, rows)))
    actual = application.fast(rows)
    assert type(actual) is tuple and len(actual) == len(rows)
    assert all(type(value) is str for value in actual)
    assert actual == direct


def hand_cases():
    examples = (
        (b"0000000000001|wall-art/posters/chevrons/navy-and-gold",
         "wall-art/posters/chevrons/navy-and-gold",
         "Wall Art > Posters > Chevrons > Navy & Gold"),
        (b"0000000000365|bags-and-cases/laptop-sleeves/offset-dots/ink-and-sand",
         "bags-and-cases/laptop-sleeves/offset-dots/ink-and-sand",
         "Bags & Cases > Laptop Sleeves > Offset Dots > Ink & Sand"),
        (b"0000000000931|home-decor/table-runners/zig-zags/dark-grey",
         "home-decor/table-runners/zig-zags/dark-grey",
         "Home Decor > Table Runners > Zig Zags > Dark Grey"),
    )
    for item, path, label in examples:
        assert reference(item) == (path, label)
        assert application.prepare(item) == path
        assert application.finish(path) == label
    a, b, c = (example[0] for example in examples)
    another = b"9999999999999|" + a[14:]
    first, second, third = (example[2] for example in examples)
    assert application.fast((another, c, a, b, c)) == (first, third, first, second, third)
    check_batch(())
    check_batch((another,))
    check_batch((a, another, a))
    check_batch((b, c, b, a, b, c))


def check_pool(seed):
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(reference, full))
    assert len({key for key, _ in pool}) == 8192
    sizes = ((0, 0), (1, 1), (2, 2), (7, 3), (32, 1), (129, 17),
             (2037, 251), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in sizes:
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n
        assert rows == application.make(seed, n, k)
        assert len(set(rows)) == len({row[:13] for row in rows}) == n
        prepared = tuple(map(application.prepare, rows))
        assert len(set(prepared)) == k
        for i, (item, path) in enumerate(zip(rows, prepared)):
            title = application.finish(path)
            printable(path, str)
            printable(title, str)
            assert (path, title) == pool[i % k] == reference(item)
        check_batch(rows)
        check_batch(rows[::-1])
        check_batch(rows[1::2] + rows[::2])
    return full


def main():
    name = application.label()
    printable(name, str)
    assert len(name) <= 60 and "|" not in name
    hand_cases()
    left, right = check_pool(1), check_pool(2)
    assert left != right and set(left).isdisjoint(right)
    mixed = left[::2] + right[::-1] + left[1::2]
    check_batch(mixed)
    check_batch(mixed[:41] * 9 + left[:77])
    # The same stock numbers can also occur in a different input catalog.
    check_batch(application.make(1, 129, 17) + left[:129] + right[:129])
    print("All catalog checks passed.")


if __name__ == "__main__":
    main()
