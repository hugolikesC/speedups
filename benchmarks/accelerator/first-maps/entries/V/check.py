"""Independent reference and boundary checks for studio preview pixels."""

import application


def reference(item):
    mix, *rgb = item.to_bytes(4, "big")
    result = 0
    for cue, base, bits in zip(rgb, (24, 48, 80), (5, 6, 5)):
        level, remainder = divmod(base * 255 + (cue - base) * mix, 255)
        if remainder * 2 > 255:
            level += 1
        result = result * (2 ** bits) + level // (2 ** (8 - bits))
    return result


def check(items, expected=None):
    if expected is None:
        expected = tuple(map(reference, items))
    scalar = tuple(map(application.convert, items))
    packed = application.fast(items)
    assert type(packed) is tuple
    assert all(type(x) is int and 0 <= x <= 65535 for x in scalar)
    assert all(type(x) is int for x in packed)
    assert scalar == expected
    assert packed == expected


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label

    # At half mix with a black cue the rounded channels are 12, 24, 40.
    # Truncation gives 1, 6, 5 and the packed pixel is 0x08C5.
    hand = (
        (0x00000000, 0x198A), (0x00FFFFFF, 0x198A),
        (0x80000000, 0x08C5), (0x7FFFFFFF, 0x8CB4), (0x80FFFFFF, 0x8CD5),
        (0xFF000000, 0), (0xFFFFFFFF, 0xFFFF),
        (0xFFFF0000, 0xF800), (0xFF00FF00, 0x07E0), (0xFF0000FF, 0x001F),
        (0xFF070307, 0), (0xFF080408, 0x0821),
    )
    check(tuple(x for x, _ in hand), tuple(y for _, y in hand))
    check(())
    check((0x80000000,) * 150)

    for n in (0, 1, 5, 7, 8, 9, 31, 64, 127, 1024, 8192):
        batches = []
        for seed in (1, 2):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == n == len(set(items))
            assert all(type(x) is int and 0 <= x < 2 ** 32 for x in items)
            assert items == application.unique(seed, n)
            check(items)
            check(items[1::2] + items[::2])
            batches.append(items)
        a, b = batches
        assert not n or a != b
        check(a[::2] + b[::-2])
        check(a[:6] * 12 + b[:200] + a[:6][::-1])
        check(b[:70] + a[:2] * 30)

    # Each color channel covers every byte at each mix level, with
    # different neighbors to test separation of the packed channels.
    for start in range(0, 256, 32):
        check(tuple((mix << 24) | (red << 16) | ((255 - red) << 8)
                    | ((137 * red + 3) & 255)
                    for mix in range(start, start + 32) for red in range(256)))

    print("Studio preview checks passed")


if __name__ == "__main__":
    main()
