"""Geometry and batch checks for the icon cropper."""

from random import Random

import application


def pixels(item):
    # Expand each hex digit separately and measure the lit pixel coordinates.
    raster = "".join(format(int(chr(digit), 16), "04b") for digit in item)
    lit = [divmod(i, 16) for i, bit in enumerate(raster) if bit == "1"]
    if not lit:
        return b"0 0 0 0"
    ys, xs = zip(*lit)
    x, y = min(xs), min(ys)
    return f"{x} {y} {max(xs) - x + 1} {max(ys) - y + 1}".encode("ascii")


def check_batch(items, independent=False):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for output in (expected, actual):
        assert all(type(box) is bytes and len(box) <= 128 for box in output)
    if independent:
        assert expected == tuple(map(pixels, items))
    return actual


def corners():
    empty = b"0000"
    examples = (
        (empty * 16, b"0 0 0 0"),
        (b"8000" + empty * 15, b"0 0 1 1"),
        (empty * 15 + b"0001", b"15 15 1 1"),
        (empty * 3 + b"2000" + empty * 4 + b"0040" + empty * 7, b"2 3 8 6"),
        (empty * 7 + b"8001" + empty * 8, b"0 7 16 1"),
        (b"000a" + empty * 15, b"12 0 3 1"),
        (b"FFFF" * 16, b"0 0 16 16"),
    )
    images, answers = zip(*examples)
    assert check_batch(images, True) == answers
    assert check_batch((images[3],) * 51) == (answers[3],) * 51
    assert check_batch(()) == ()
    # Test every one-pixel location, including all row boundaries.
    isolated = tuple(b"%064X" % (1 << (255 - i)) for i in range(256))
    expected = tuple(b"%d %d 1 1" % (i % 16, i // 16) for i in range(256))
    assert check_batch(isolated, True) == expected


def main():
    label = application.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    corners()
    assert check_batch(application.unique(1, 1)) == (b"4 15 12 1",)
    batches = []
    digits = set(b"0123456789ABCDEF")
    for seed in (1, 2):
        whole = application.unique(seed, 8192)
        assert type(whole) is tuple and len(whole) == len(set(whole)) == 8192
        assert whole == application.unique(seed, 8192)
        assert all(type(item) is bytes and len(item) == 64 and set(item) <= digits
                   for item in whole)
        baseline = check_batch(whole)
        assert {box.split()[2] for box in baseline} == {b"12", b"13", b"14", b"15"}
        assert check_batch(whole[::-1]) == baseline[::-1]
        for n in (0, 1, 2, 17, 129):
            items = application.unique(seed, n)
            assert type(items) is tuple and items == whole[:n]
            assert check_batch(items, True) == baseline[:n]

        rng = Random(seed)
        scattered = []
        for _ in range(80):
            bits = 0
            for pixel in rng.sample(range(256), rng.randint(2, 18)):
                bits |= 1 << pixel
            scattered.append(b"%064x" % bits)
        rng.shuffle(scattered)
        check_batch(tuple(scattered), True)
        batches.append(whole)

    a, b = batches
    assert set(a).isdisjoint(b)
    pool = a[::13] + b[::17]
    mixed = pool[::2] + pool[::-1] + a[:30] * 3 + pool[1::2]
    check_batch(mixed)
    assert check_batch((a[0], b[-1], a[0])) == (pixels(a[0]), pixels(b[-1]), pixels(a[0]))


if __name__ == "__main__":
    main()
