"""Differential checks using exact rational scaling as an independent model."""

from fractions import Fraction
from itertools import product
import re

import application


def reference(item):
    code, source, panel, tag = item.split(" ")
    assert re.fullmatch(r"[0-9]{10}-[0-9]{4}", code)
    assert tag in tuple("12345678")
    for pair in (source, panel):
        assert re.fullmatch(r"[1-9][0-9]{0,4}x[1-9][0-9]{0,4}", pair)
    original = tuple(map(int, source.split("x")))
    target = tuple(map(int, panel.split("x")))
    if tag in ("5", "6", "7", "8"):
        original = original[::-1]
    scale = min(Fraction(1), *(Fraction(b, a) for a, b in zip(original, target)))
    w, h = (max(1, int(scale * d + Fraction(1, 2))) for d in original)
    x, y = (target[0] - w) // 2, (target[1] - h) // 2
    return f"{w}x{h}+{x}+{y}"


def check_batch(items, expected=None, independent=False):
    saved = tuple(list(items))
    direct = tuple(map(application.convert, items))
    fast = application.fast(items)
    assert type(fast) is tuple and len(fast) == len(items)
    assert all(type(x) is str and 0 < len(x) <= 128 for x in direct)
    assert all(type(x) is str for x in fast)
    assert fast == direct and items == saved
    if expected is not None:
        assert direct == expected
    if independent:
        assert direct == tuple(map(reference, items))


def hand_cases():
    # Two revisions of the same catalogue entry can require different layouts.
    pairs = (
        ("0000000001-0001 6000x4000 480x320 1", "480x320+0+0"),
        ("0000000001-0001 6000x4000 480x320 6", "213x320+133+0"),
        ("0000000001-0002 321x200 640x481 3", "321x200+159+140"),
        ("0000000001-0003 4x3 2x2 4", "2x2+0+0"),
        ("0000000001-0004 1x99999 8x4 8", "8x1+0+1"),
        ("0000000001-0005 200x400 320x240 5", "320x160+0+40"),
        ("0000000001-0006 20x11 11x5 7", "3x5+4+0"),
        ("0000000002-0001 6000x4000 480x320 2", "480x320+0+0"),
    )
    records, layouts = zip(*pairs)
    check_batch(records, layouts, True)
    check_batch(records[::-1] * 8, layouts[::-1] * 8)
    check_batch(records[:1] * 128, layouts[:1] * 128)
    # Include every tag with portrait, square and landscape panels.
    edges = tuple(f"0000000002-0001 {w}x{h} {a}x{b} {tag}"
                  for w, h, a, b in product((1, 2, 5, 8), repeat=4)
                  for tag in range(1, 9))
    check_batch(edges, independent=True)


def generated(seed):
    large = application.unique(seed, 8192)
    for n in (0, 1, 2, 7, 31, 32, 33, 127, 8192):
        items = application.unique(seed, n)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == large[:n] == application.unique(seed, n)
        assert all(type(s) is str and 1 <= len(s) <= 96
                   and s.isascii() and s.isprintable() for s in items)
        check_batch(items, independent=(n == 8192))
    check_batch(large[1::2] + large[::2])
    check_batch(large[:16] + large[17:18] * 100 + large[-16:])
    return large


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    check_batch((), ())
    hand_cases()
    first, second = generated(1), generated(2)
    assert set(first).isdisjoint(second)
    mixed = tuple(x for pair in zip(first[::2], second[1::2]) for x in pair)
    check_batch(mixed[::-1])
    check_batch(mixed[:37] * 16 + mixed[2:33] * 7)
    check_batch(first[:32])
    print("Gallery layout checks passed")


if __name__ == "__main__":
    main()
