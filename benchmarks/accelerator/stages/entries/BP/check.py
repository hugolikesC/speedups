"""Check the catalog grammar, residue classes and batch headings."""

from itertools import permutations

import application as app


def printable(text, limit=120):
    assert type(text) is str and 1 <= len(text) <= limit
    assert text.isascii() and text.isprintable()


def inspect_record(item):
    printable(item)
    path, number = item.split("|")
    assert len(number) == 13 and number.isdecimal()
    parts = path.split(" / ")
    assert len(parts) == 5
    assert all(field and field == " ".join(field.split()) for field in parts)
    assert all(word.isalpha() and word.islower()
               for field in parts for word in field.split())
    return path, number


def heading(path):
    # The catalog uses lowercase words. Capitalize the initials explicitly.
    return " / ".join(" ".join(word[0].upper() + word[1:] for word in field.split())
                      for field in path.split(" / "))


def compare(items):
    wanted = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == wanted
    for entry in actual:
        printable(entry)


def examples():
    paths = (
        "wall tiles / ceramic / square / matte / deep blue",
        "wall tiles / ceramic / square / matte / cool gray",
        "floor tiles / porcelain / basket weave / satin / cool gray",
    )
    expected = (
        "Wall Tiles / Ceramic / Square / Matte / Deep Blue",
        "Wall Tiles / Ceramic / Square / Matte / Cool Gray",
        "Floor Tiles / Porcelain / Basket Weave / Satin / Cool Gray",
    )
    items = (paths[0] + "|0000000000042", paths[1] + "|0000000000043",
             paths[2] + "|0000000000044", paths[0] + "|0000000000045")
    assert tuple(map(app.prepare, items)) == paths + paths[:1]
    assert tuple(map(app.finish, paths)) == expected
    assert app.fast(items) == expected + expected[:1]
    for order in permutations(items):
        compare(order)
    compare(items * 7)
    compare(())


def check_pool(seed):
    full = app.make(seed, 8192, 8192)
    assert type(full) is tuple and len(full) == 8192
    base = tuple(inspect_record(item)[0] for item in full)
    assert len(set(base)) == 8192
    parents, shades = zip(*(path.rsplit(" / ", 1) for path in base))
    assert len(set(parents)) <= 512 and len(set(shades)) <= 64
    for n, k in ((0, 0), (1, 1), (32, 1), (17, 17), (129, 17),
                 (257, 32), (531, 199), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == app.make(seed, n, k)
        assert len(set(items)) == n
        numbers = set()
        paths = set()
        for i, item in enumerate(items):
            path, number = inspect_record(item)
            prepared = app.prepare(item)
            printable(prepared)
            assert prepared == path == base[i % k]
            result = app.finish(prepared)
            printable(result)
            assert result == heading(path)
            numbers.add(number)
            paths.add(path)
        assert len(numbers) == n and len(paths) == k
        compare(items)
        compare(items[::-1])
        compare(items[1::2] + items[::2])
    return full


def check():
    name = app.label()
    printable(name, 60)
    assert "|" not in name
    examples()
    a = check_pool(1)
    b = check_pool(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    mixed = a[::4] + b[1::3] + a[::4] + (b[3],) * 50
    compare(mixed)
    compare(tuple(sorted(mixed)))
    compare((a[6],) * 8192)
    compare(a)


if __name__ == "__main__":
    check()
    print("Catalog paths and batch headings passed.")
