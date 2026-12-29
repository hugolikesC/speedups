"""Check category extraction, formatting and batch order."""

import application


def printable(value, limit=120):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def compare(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for value in actual:
        printable(value)
    return actual


def hand():
    examples = (
        ("0000/lamp.png", 0, "Lighting / 000"),
        ("0007/pendant-front.jpg", 7, "Lighting / 007"),
        ("0999/spot.tif", 999, "Lighting / 999"),
        ("1000/chair.png", 1000, "Seating / 000"),
        ("2165/desk.jpg", 2165, "Tables / 165"),
        ("3027/cabinet.jpg", 3027, "Storage / 027"),
        ("4008/linen.jpg", 4008, "Textiles / 008"),
        ("5201/runner.jpg", 5201, "Rugs / 201"),
        ("6400/oval.jpg", 6400, "Mirrors / 400"),
        ("7009/cup.jpg", 7009, "Tableware / 009"),
        ("8120/skillet.jpg", 8120, "Cookware / 120"),
        ("9999/vase.webp", 9999, "Decor / 999"),
        ("4008/linen-detail.jpg", 4008, "Textiles / 008"),
    )
    for item, number, title in examples:
        assert application.prepare(item) == number
        assert application.finish(number) == title
    assert compare(tuple(item for item, _, _ in examples)) == tuple(
        title for _, _, title in examples
    )
    assert compare(()) == ()


def generated(seed):
    # The full pool supplies one category for each possible residue.
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (258, 129),
                 (8192, 127), (8191, 8190), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        categories = set()
        images = set()
        for i, item in enumerate(items):
            printable(item)
            directory, filename = item.split("/", 1)
            assert len(directory) == 4 and directory.isdigit() and filename
            images.add(filename)
            number = application.prepare(item)
            assert type(number) is int and 0 <= number < 10000
            assert number == int(directory) == pool[i % k]
            categories.add(number)
            printable(application.finish(number))
        assert len(images) == n and len(categories) == k
        compare(items)
        compare(items[1::2] + items[::2])
    return full


def main():
    title = application.label()
    printable(title, 60)
    assert "|" not in title
    hand()
    first = generated(1)
    second = generated(2)
    assert first != second
    assert application.prepare(first[0]) != application.prepare(second[0])
    # Together these two unpermuted pools exercise every valid directory.
    assert {int(item[:4]) for item in first + second} == set(range(10_000))
    compare(first[::-1])
    compare(second[:3] * 83)
    mixed = first[::11] + second[::-7] + first[:53] * 3
    before = compare(mixed)
    compare(second)
    assert compare(mixed) == before


if __name__ == "__main__":
    main()
