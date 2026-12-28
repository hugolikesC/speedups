"""Crop monochrome label icons for an SVG preview."""

from operator import itemgetter
from struct import unpack


def label():
    return "Tight SVG view boxes for monochrome label icons"


def unique(seed, n):
    """Make 16 by 16 icon masks showing miniature bar charts."""
    # Each stroke adds one pixel in the same column of the next row.
    strokes = [1]
    for _ in range(11):
        strokes.append((strokes[-1] << 16) | 1)

    icons = []
    for index in range(n):
        # Permute serial numbers into distinct twelve-column height profiles.
        serial = (seed - 1) * 8192 + index
        profile = serial * 5**18 % (12**12)
        # Some charts have a gap between equal groups of bars.
        placement, gaps = divmod(profile, 4)
        group = 12 // (gaps + 1)
        below = placement % 5
        right = (placement // 5) % (5 - gaps)
        bits = 0
        for column in range(12):
            if column and column % group == 0:
                bits <<= 1
            profile, height = divmod(profile, 12)
            bits = (bits << 1) | strokes[height]
        bits <<= 16 * below + right
        icons.append(b"%064X" % bits)
    return tuple(icons)


def convert(item):
    """Return the tight ink rectangle as ASCII x, y, width and height."""
    rows = unpack(">16H", bytes.fromhex(item.decode("ascii")))
    columns = 0
    for y, row in enumerate(rows):
        if row:
            if not columns:
                top = y
            bottom = y + 1
            columns |= row
    if not columns:
        return b"0 0 0 0"
    left = 16 - columns.bit_length()
    padding = (columns & -columns).bit_length() - 1
    return b"%d %d %d %d" % (left, top, 16 - left - padding, bottom - top)


def fast(items):
    """Decode each distinct mask once and fold its rows in four steps."""
    if not items:
        return ()
    masks = dict.fromkeys(items)
    boxes = {}
    for item in masks:
        bits = int(item, 16)
        if not bits:
            masks[item] = b"0 0 0 0"
            continue
        top = (256 - bits.bit_length()) // 16
        bottom = 16 - ((bits & -bits).bit_length() - 1) // 16

        # Each shift overlays equal columns from two blocks of rows.
        columns = bits | (bits >> 128)
        columns |= columns >> 64
        columns |= columns >> 32
        columns |= columns >> 16
        columns &= 65535
        left = 16 - columns.bit_length()
        right = 17 - (columns & -columns).bit_length()
        rect = (left, top, right - left, bottom - top)
        text = boxes.get(rect)
        if text is None:
            text = boxes[rect] = b"%d %d %d %d" % rect
        masks[item] = text

    if len(masks) == len(items):
        return tuple(masks.values())
    if len(masks) == 1:
        return (masks[items[0]],) * len(items)
    return itemgetter(*items)(masks)
