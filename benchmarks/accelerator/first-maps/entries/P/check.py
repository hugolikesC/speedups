"""Independent checks of grid counts, including tiny and partial images."""

import application


def record(width, height):
    return (width - 1) * 1048576 + height - 1


def count_directly(item):
    """Count level grids in original coordinates, without iterative resizing."""
    w, h = divmod(item, 1048576)
    width, height = w + 1, h + 1
    scale = 1
    total = 1  # The last level is one pixel.
    while scale < max(width, height):
        span = 256 * scale
        total += -(-width // span) * -(-height // span)
        scale *= 2
    return total


def compare(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple
    assert all(type(x) is int and 0 < x < 2**62 for x in actual)
    assert all(type(x) is int and 0 < x < 2**62 for x in expected)
    assert actual == expected == tuple(map(count_directly, items))


def boundaries():
    cases = (
        (1, 1, 1), (2, 1, 2), (128, 128, 8), (129, 128, 9), (256, 256, 9),
        (257, 1, 11), (257, 257, 13), (512, 512, 13), (513, 256, 14),
        (513, 513, 22), (768, 768, 22), (1024, 512, 19), (1024, 1024, 29),
        (1025, 1025, 47), (2049, 1025, 77), (1, 1048576, 8199),
    )
    images = tuple(record(w, h) for w, h, _ in cases)
    answers = tuple(answer for _, _, answer in cases)
    assert tuple(map(application.convert, images)) == answers
    assert application.fast(images) == answers
    assert application.fast(images[::-1]) == answers[::-1]
    sizes = (1, 2, 3, 127, 128, 129, 255, 256, 257, 511, 512, 513, 1023,
             1024, 1025, 2048, 2049, 4097, 65535, 65536, 65537, 524288)
    edges = tuple(record(w, h) for w in sizes for h in sizes)
    compare(edges + (10**12, 0, 10**12))
    compare(edges[::-1] + images * 3)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    compare(())
    boundaries()
    for seed in (1, 2):
        for n in (0, 1, 9, 255, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert items == application.unique(seed, n)
            compare(items)
    a = application.unique(1, 513)
    b = application.unique(2, 513)
    assert a != b
    compare(a[1::2] + a[::2])
    compare(b[::-1] + a + b[::7] + a[:3] * 13)
    print("All image pyramid checks passed.")


if __name__ == "__main__":
    main()
