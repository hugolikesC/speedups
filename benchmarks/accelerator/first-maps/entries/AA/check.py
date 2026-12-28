"""Check exact output, geometry and first-batch reuse."""

from math import gcd

import application


def batch(items):
    results = application.fast(items)
    assert type(results) is tuple
    assert results == tuple(map(application.convert, items))
    for result in results:
        assert type(result) is bytes and len(result) <= 128
    return results


def hand_cases():
    cases = (
        (b"panel.tif 6000x4000 0 800x800",
         b"panel.tif rotate=0 crop=1000,0,4000,4000 resize=800x800"),
        (b"vase.tif 4032x3024 90 960x540",
         b"vase.tif rotate=90 crop=0,1165,3024,1701 resize=960x540"),
        (b"lamp.tif 3025x4033 180 800x600",
         b"lamp.tif rotate=180 crop=0,882,3024,2268 resize=800x600"),
        (b"banner.tif 6000x4000 270 400x500",
         b"banner.tif rotate=270 crop=0,500,4000,5000 resize=400x500"),
        (b"another-panel.tif 6000x4000 0 800x800",
         b"another-panel.tif rotate=0 crop=1000,0,4000,4000 resize=800x800"),
        (b"panel.tif 4032x3024 0 800x600",
         b"panel.tif rotate=0 crop=0,0,4032,3024 resize=800x600"),
    )
    for item, expected in cases:
        assert application.convert(item) == expected
    items, expected = zip(*cases)
    assert batch(items) == expected
    assert batch(items[::-1] + items) == expected[::-1] + expected
    assert batch(()) == ()
    assert batch((items[1],) * 40) == (expected[1],) * 40


def geometry(item, result):
    name, source, angle, tile = item.split()
    output_name, rotation, crop, resize = result.split()
    assert output_name == name and rotation == b"rotate=" + angle
    assert resize == b"resize=" + tile and crop.startswith(b"crop=")
    source_w, source_h = map(int, source.split(b"x"))
    assert int(angle) in (0, 90, 180, 270)
    if int(angle) % 180:
        source_w, source_h = source_h, source_w
    tw, th = map(int, tile.split(b"x"))
    x, y, w, h = map(int, crop[5:].split(b","))
    assert x >= 0 and y >= 0 and w >= tw > 0 and h >= th > 0
    assert w * th == h * tw
    assert source_w - 2 * x - w in (0, 1)
    assert source_h - 2 * y - h in (0, 1)
    # A single additional unit of the reduced ratio must no longer fit.
    assert w + tw // gcd(tw, th) > source_w or h + th // gcd(tw, th) > source_h


def generated(seed):
    for n in (0, 1, 3, 31, 240, 8192):
        rows = application.unique(seed, n)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.unique(seed, n)
        for item, result in zip(rows, batch(rows)):
            assert type(item) is bytes and 1 <= len(item) <= 96
            assert all(32 <= code <= 126 for code in item)
            assert type(application.convert(item)) is bytes
            geometry(item, result)
    return rows


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60 and "|" not in label
    assert label.isascii() and label.isprintable()
    hand_cases()
    a, b = generated(1), generated(2)
    assert set(a).isdisjoint(b)
    batch(a[1::2] + a[::2])
    mixed = a[::37] + b[::-29]
    batch(mixed[::-1] + mixed[::3] + mixed + (a[0],) * 31)


if __name__ == "__main__":
    main()
