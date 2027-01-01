"""Count seconds when a gallery's slide and caption loops show the same exhibit.

Both displays start on exhibit zero. Test joint wraps, the complementary
mismatch count, and directional comparisons that distinguish the displays.
Empty windows must skip division even when a setting is invalid.
"""


def matched(n, slide, caption, exhibits):
    return sum((t // slide) % exhibits == (t // caption) % exhibits
               for t in range(n))


def mismatched(n, slide, caption, exhibits):
    return sum((t // caption) % exhibits != (t // slide) % exhibits
               for t in range(n))


def caption_lower(n, slide, caption):
    return sum((t // caption) % 12 < (t // slide) % 12 for t in range(n))


def slide_higher(n, slide, caption):
    return sum((t // slide) % 12 > (t // caption) % 12 for t in range(n))


def frozen_slide(n, slide, caption):
    return sum((0 // slide) % 12 == (t // caption) % 12 for t in range(n))


def window(start, n, slide, caption):
    return sum((t // slide) % 12 == (t // caption) % 12
               for t in range(start, start + n))


def cases():
    # The 24- and 40-second holds both restart after 12 * 120 seconds.
    wrap = 12 * 120
    return (
        (matched, (wrap - 1, 24, 40, 12), {}),
        (matched, (wrap, 24, 40, 12), {}),
        (matched, (wrap + 1, 24, 40, 12), {}),
        (mismatched, (wrap + 1, 24, 40, 12), {}),
        (matched, (4800, 100, 50, 48), {}),
        (mismatched, (4801, 100, 50), {"exhibits": 48}),
        (matched, (4999, 198, 200, 48), {}),
        (matched, (3601, 180, 200, 2), {}),
        (matched, (1, 200, 198, 48), {}),
        (matched, (0, 0, 20, 12), {}),
        (mismatched, (-1, 30, 0, 0), {}),
        (matched, (560, 12, 15, 0), {}),
        (mismatched, (550, 12, 0, 6), {}),
        (caption_lower, (wrap + 97, 24, 40), {}),
        (slide_higher, (wrap + 97, 24, 40), {}),
        (caption_lower, (wrap + 97, 40, 24), {}),
        (frozen_slide, (wrap + 1, 24, 40), {}),
        (frozen_slide, (0, 0, 40), {}),
        (frozen_slide, (1, 0, 40), {}),
        (window, (wrap * 10**11 - 1, wrap + 2, 24, 40), {}),
        (window, (-wrap - 1, 600, 24, 40), {}),
        (window, (wrap, 0, 0, 0), {}),
    )
