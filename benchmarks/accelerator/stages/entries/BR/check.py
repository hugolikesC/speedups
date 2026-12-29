"""Check the packed record layout, category links and batch order."""

import application as app


def check_batch(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == expected
    for direct, fast in zip(expected, actual):
        assert type(direct) is str and type(fast) is str
        assert 1 <= len(fast) <= 120 and fast.isascii() and fast.isprintable()


def hand_examples():
    examples = (
        (0x47423237002A, b"GB27", "/catalog/garden/b/gb27.html"),
        (0x414130300001, b"AA00", "/catalog/art/a/aa00.html"),
        (0x47423037002A, b"GB07", "/catalog/garden/b/gb07.html"),
        (0x485A3939FFFF, b"HZ99", "/catalog/hardware/z/hz99.html"),
        (0x424230370001, b"BB07", "/catalog/books/b/bb07.html"),
        (0x4742323700FF, b"GB27", "/catalog/garden/b/gb27.html"),
    )
    for raw, tag, path in examples:
        assert app.prepare(raw) == tag
        assert app.finish(tag) == path
        assert app.fast((raw,)) == (path,)
    items = tuple(raw for raw, _, _ in examples)
    assert app.fast(items) == tuple(path for _, _, path in examples)
    check_batch(items + items[::-1])
    assert app.make(1, 1, 1) == (0x414130300001,)


def check_generator(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, full))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (7, 3), (129, 17), (511, 510),
                 (2048, 32), (8192, 1), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == app.make(seed, n, k)
        tags = tuple(map(app.prepare, items))
        assert len(set(tags)) == k
        for i, (raw, tag) in enumerate(zip(items, tags)):
            assert type(raw) is int and 0 <= raw <= 10**15
            assert type(tag) is bytes and len(tag) == 4
            assert tag == pool[i % k] == raw.to_bytes(6, "big")[:4]
            assert 65 <= tag[0] <= 72 and 65 <= tag[1] <= 90
            assert tag[2:].isdigit()
        check_batch(items)
        check_batch(items[1::2] + items[::2][::-1])
    return full


def check_schema():
    # Check every tag independently of the generator's ordinal arithmetic.
    departments = ("art", "books", "crafts", "decor", "electronics",
                   "furniture", "garden", "hardware")
    for name in departments:
        items, expected = [], []
        for section in "abcdefghijklmnopqrstuvwxyz":
            for number in range(100):
                slug = f"{name[0]}{section}{number:02d}"
                tag = slug.upper().encode("ascii")
                serial = b"\x00\x00" if number % 2 else b"\xff\xff"
                raw = int.from_bytes(tag + serial, "big")
                assert app.prepare(raw) == tag
                items.append(raw)
                expected.append(f"/catalog/{name}/{section}/{slug}.html")
        assert app.fast(tuple(items)) == tuple(expected)
        check_batch(tuple(items))


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand_examples()
    check_batch(())
    first = check_generator(1)
    second = check_generator(2)
    assert first != second
    mixed = tuple(x for pair in zip(first[::3], second[::-3]) for x in pair)
    check_batch(mixed + first[:7] * 30 + mixed[:12])
    check_batch((first[-1],) * 90)
    check_schema()
    print("Catalog stages and all 20800 category links passed.")


if __name__ == "__main__":
    main()
