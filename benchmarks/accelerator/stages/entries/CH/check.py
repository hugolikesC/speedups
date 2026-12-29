"""Check metadata generation, exact geometry, and batch equivalence."""

from fractions import Fraction

import application


def text(value):
    assert type(value) is str
    assert 1 <= len(value) <= 120 and value.isascii() and value.isprintable()


def reference(profile):
    turn, geometry = profile.split("|")
    pixels, sample = geometry.split("@")
    w, h = map(int, pixels.split("x"))
    a, b = map(int, sample.split(":"))
    shape = Fraction(w, h) * Fraction(a, b)
    if int(turn) % 180:
        shape = 1 / shape
    half = Fraction(1, 2)
    width = max(1, int(min(256, 256 * shape) + half))
    height = max(1, int(min(256, 256 / shape) + half))
    return f"{width}x{height}+{(256 - width) // 2}+{(256 - height) // 2}"


def compare(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple
    for value in direct:
        text(value)
    for value in actual:
        text(value)
    assert actual == direct
    if expected is not None:
        assert actual == expected


def hand():
    examples = (
        ("A|90|1920x1080@1:1", "144x256+56+0"),
        ("B|180|720x480@8:9", "256x192+0+32"),
        ("C|270|720x576@16:15", "192x256+32+0"),
        ("D|0|640x480@3:4", "256x256+0+0"),
        ("E|0|512x257@1:1", "256x129+0+63"),
        ("F|0|65536x1@1:1", "256x1+0+127"),
        ("G|270|3x7@1:1", "256x110+0+73"),
        ("H|0|800x600@1:2", "171x256+42+0"),
        ("I|180|1920x1080@1:1", "256x144+0+56"),
    )
    assert application.prepare(examples[0][0]) == "90|1920x1080@1:1"
    items, expected = zip(*examples)
    compare(items, expected)
    compare(items[::-1] + items * 3, expected[::-1] + expected * 3)
    compare((), ())


def boundaries():
    # Exercise both sides of each rounding threshold and the exact half.
    records = tuple(f"R{i}-{turn}|{turn}|1024x{i}@1:1"
                    for i in range(1, 1024) if i % 4
                    for turn in (0, 90, 180, 270))
    compare(records, tuple(reference(s.split("|", 1)[1]) for s in records))


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    profiles = tuple(map(application.prepare, pool))
    canonical = tuple(map(reference, profiles))
    cases = ((0, 0), (1, 1), (2, 1), (32, 1), (32, 31), (129, 17),
             (521, 64), (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in cases:
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert len({item.partition("|")[0] for item in items}) == n
        prepared = tuple(map(application.prepare, items))
        assert len(set(prepared)) == k
        for i, (item, profile) in enumerate(zip(items, prepared)):
            text(item)
            text(profile)
            assert profile == item.split("|", 1)[1] == profiles[i % k]
        compare(items, tuple(canonical[i % k] for i in range(n)))
        compare(items[1::2] + items[::2])
    return pool


def main():
    name = application.label()
    text(name)
    assert len(name) <= 60 and "|" not in name
    hand()
    boundaries()
    one, two = generated(1), generated(2)
    assert one != two
    assert application.prepare(one[0]) != application.prepare(two[0])
    mixed = one[::11] + two[::-13]
    compare(mixed + mixed[::-1] + one[9:10] * 37)
    compare(two[::-1])


if __name__ == "__main__":
    main()
