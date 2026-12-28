"""Check zoom tile counts by growing each tile's footprint in the source."""

import application


def pack(width, height):
    return (width - 1) * 65536 + height - 1


def reference(item):
    right, bottom = divmod(item, 65536)
    width, height = right + 1, bottom + 1
    span = 256
    total = 0
    while True:
        across = -(-width // span)
        down = -(-height // span)
        total += across * down
        if span >= max(width, height):
            return total
        span *= 2


def compare(items):
    expected = tuple(map(reference, items))
    direct = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(t) is int and 1 <= t <= 87381 for t in batch)
    assert all(type(t) is int for t in direct)
    assert expected == direct == batch


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    examples = (
        (1, 1, 1), (256, 256, 1), (257, 1, 3), (512, 512, 5),
        (513, 257, 9), (513, 513, 14), (1025, 257, 16),
        (2048, 2048, 85), (2049, 2049, 120), (65536, 1, 511),
        (65536, 257, 767), (65536, 65536, 87381),
    )
    edges = tuple(pack(w, h) for w, h, _ in examples)
    expected = tuple(total for _, _, total in examples)
    assert tuple(map(application.convert, edges)) == expected
    assert application.fast(edges) == expected
    compare(edges[::-1] + edges + edges[3:6] * 5)
    compare(())

    large = []
    for seed in (1, 2):
        for n in (0, 1, 3, 32, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(i) is int and 0 <= i < 2**32 <= 10**12 for i in items)
            assert items == application.unique(seed, n)
            compare(items)
        large.append(items)
    a, b = large
    assert a != b
    compare(a[1::2] + a[::2])
    compare(b[::-1])
    compare(a[:500] + b[23:240] * 3 + a[5:15] * 50 + b[5::-1])
    compare((a[0],) * 8192)

    # Every possible tile grid, with both exact tile edges and partial tiles.
    for start in range(0, 256, 32):
        grids = tuple(pack(256 * x + 1, 256 * y + 256)
                      for x in range(start, start + 32) for y in range(256))
        compare(grids)
    print("Passed hand cases, both seeds, mixed batches and all 65536 grid shapes")


if __name__ == "__main__":
    main()
