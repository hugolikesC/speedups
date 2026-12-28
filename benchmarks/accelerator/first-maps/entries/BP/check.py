"""Check the style grammar, token spelling and batch reconstruction."""

import application as app


def expected(item):
    family, face, size, height = item.split("/")
    assert family.replace(" ", "").isalpha()
    assert face.replace(" ", "").isalpha()
    assert size.endswith("px") and height.endswith("px")
    number = size[:-2].split(".")
    assert len(number) == 1 or number[1:] == ["5"]
    whole = int(number[0])
    assert 10 <= whole <= 41
    gap = int(height[:-2]) - whole - (len(number) == 2)
    assert 1 <= gap <= 8
    parts = ("-".join(family.casefold().split()), "-".join(face.casefold().split()),
             "p".join(number) + "px", height)
    return "--type-" + "_".join(parts)


def verify(items):
    direct = tuple(map(app.convert, items))
    result = app.fast(items)
    assert type(result) is tuple and result == direct
    assert all(type(x) is str and len(x) <= 128 for x in result)
    assert all(type(x) is str and len(x) <= 128 for x in direct)


def generated(seed, n):
    items = app.unique(seed, n)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert all(type(x) is str and 1 <= len(x) <= 96 and x.isascii()
               and x.isprintable() for x in items)
    assert items == app.unique(seed, n)
    names = tuple(map(app.convert, items))
    assert names == tuple(map(expected, items))
    assert len(set(names)) == n
    verify(items)
    return items


def check():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    examples = {
        "Column Sans/Regular/10px/11px": "--type-column-sans_regular_10px_11px",
        "Tile Mono/Semi Bold Italic/16.5px/22px":
            "--type-tile-mono_semi-bold-italic_16p5px_22px",
        "Grid Mono/Extra Bold Italic/41.5px/50px":
            "--type-grid-mono_extra-bold-italic_41p5px_50px",
    }
    for item, name in examples.items():
        assert app.convert(item) == expected(item) == name
    verify(tuple(examples) * 5)
    verify(())
    a, b = (generated(seed, 8192) for seed in (1, 2))
    assert a != b
    for seed in (1, 2):
        for n in (0, 1, 2, 7, 8, 9, 16, 67, 513):
            generated(seed, n)
    verify(a[::-1])
    verify(b[1::2] + b[::2])
    verify((a[0],) * 8192)
    verify(a[:8] * 3)
    verify(b[:9] * 2)
    verify(a[:9] * 2 + a[9:10])
    verify(a[:95] + b[:63] + a[45:94])
    mixed = a[::17] + b[::-31]
    verify(mixed + mixed[::-1] + mixed[::7])
    verify(tuple(sorted(mixed)))


if __name__ == "__main__":
    check()
    print("Style generation, token spelling and ordered batch checks passed.")
