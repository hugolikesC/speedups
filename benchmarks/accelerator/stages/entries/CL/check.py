"""Independent tile geometry and first-batch checks."""

import application


def printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and min(value) >= 32 and max(value) < 127


def reference(spec):
    """Compute each grid directly in coordinates of the original scan."""
    tag, dimensions = spec.decode("ascii").split()
    assert tag in ("R0", "R1", "R2", "R3")
    w, h = map(int, dimensions.split("x"))
    assert 1 <= w <= 16384 and 1 <= h <= 16384
    assert dimensions == f"{w}x{h}"
    if tag in ("R1", "R3"):
        w, h = h, w
    fields = [tag, f"{w}x{h}"]
    offset = 0
    for zoom in range(7):
        span = 256 << zoom
        across = len(range(0, w, span))
        down = len(range(0, h, span))
        fields.append(f"{across}x{down}@{offset}")
        if span >= max(w, h):
            return " ".join(fields).encode("ascii")
        offset += across * down
    raise AssertionError("missing final tile")


def compare(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(map(printable, direct)) and all(map(printable, actual))
    assert actual == direct
    if expected is not None:
        assert actual == expected
    return actual


def examples():
    cases = (
        (b"R0 1x1", b"R0 1x1 1x1@0"),
        (b"R1 1280x720", b"R1 720x1280 3x5@0 2x3@15 1x2@21 1x1@23"),
        (b"R2 513x256", b"R2 513x256 3x1@0 2x1@3 1x1@5"),
        (b"R3 1x257", b"R3 257x1 2x1@0 1x1@2"),
        (b"R3 256x256", b"R3 256x256 1x1@0"),
        (b"R0 16384x16384",
         b"R0 16384x16384 64x64@0 32x32@4096 16x16@5120 8x8@5376 4x4@5440 2x2@5456 1x1@5460"),
    )
    items = tuple(b"%013d|" % i + spec for i, (spec, _) in enumerate(cases))
    assert tuple(map(application.prepare, items)) == tuple(spec for spec, _ in cases)
    compare(items, tuple(answer for _, answer in cases))
    compare((), ())

    # Cover every starting grid twice, varying the orientation and pixel edges.
    records = []
    expected = []
    for x in range(1, 65):
        for y in range(1, 65):
            for w, h, turn in ((256 * x, 256 * y - 255, 0),
                               (256 * y, 256 * x - 255, 3)):
                spec = b"R%d %dx%d" % (turn, w, h)
                records.append(b"%013d|" % len(records) + spec)
                expected.append(reference(spec))
    compare(tuple(records), tuple(expected))


def generated(seed):
    bank = application.make(seed, 8192, 8192)
    specs = tuple(map(application.prepare, bank))
    answers = tuple(map(reference, specs))
    for n, k in ((0, 0), (1, 1), (32, 1), (19, 6), (129, 17), (257, 256),
                 (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert all(map(printable, items))
        prepared = tuple(map(application.prepare, items))
        assert all(map(printable, prepared)) and len(set(prepared)) == k
        for i, (item, spec) in enumerate(zip(items, prepared)):
            number, separator, suffix = item.partition(b"|")
            assert len(number) == 13 and number.isdigit() and separator == b"|"
            assert spec == suffix == specs[i % k]
        want = tuple(answers[i % k] for i in range(n))
        compare(items, want)
        compare(items[1::2] + items[::2], want[1::2] + want[::2])
    return bank


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    examples()
    first, second = generated(1), generated(2)
    assert first != second and set(first).isdisjoint(second)
    assert application.prepare(first[0]) != application.prepare(second[0])
    mixed = first[::43] + second[::-37] + first[:9] * 5 + second[-1:] * 20
    saved = compare(mixed)
    compare(mixed[::-1], saved[::-1])
    compare(first[:1] * 32)
    assert saved == tuple(reference(item.split(b"|")[1]) for item in mixed)


if __name__ == "__main__":
    main()
