"""Size drawing index tabs for a fixed all-caps display face."""

_NARROW = b" I1.!:"
_MARKS = b"-/()[]"
_WIDE = b"MW@"


def label():
    return "Snap drawing index tab widths to a four-pixel grid"


def unique(seed, n):
    titles = (
        b"Ceiling plan", b"Wall details", b"Lighting grid", b"West wing",
        b"Window schedule", b"Stair section", b"Entry canopy", b"Roof plan",
        b"Millwork (interior)", b"Room layout", b"Partition key", b"Floor finishes",
    )
    start = seed * 104729
    project = (start // 10000) % 10000
    offset = start // 100000000
    labels = []
    for i in range(n):
        # A step coprime to 10000 visits every sheet number before repeating.
        sheet = (start + 73 * i) % 10000
        title = titles[(sheet + offset) % len(titles)]
        labels.append(b"%04d-%04d / %s" % (project, sheet, title))
    return tuple(labels)


def convert(item):
    width = 12 + len(item) - 1  # Two margins and the gaps between glyphs.
    for glyph in item.upper():
        if glyph in _NARROW:
            width += 3
        elif glyph in _MARKS:
            width += 4
        elif glyph in _WIDE:
            width += 10
        else:
            width += 7
    return ((width + 3) // 4) * 4


def fast(items):
    if len(items) < 2:
        return tuple(map(convert, items))

    # Each advance pays for one trailing pixel, including the last glyph.
    advances = bytearray([8]) * 256
    for group, step in ((_NARROW, 4), (_MARKS, 5), (_WIDE, 11)):
        for glyph in group + group.lower():
            advances[glyph] = step

    # Add 12 for padding, subtract the last gap, then add 3 to round up.
    widths = dict.fromkeys(items)
    if len(widths) == len(items):
        return tuple((sum(text.translate(advances)) + 14) & -4 for text in items)
    for text in widths:
        widths[text] = (sum(text.translate(advances)) + 14) & -4
    return tuple(map(widths.__getitem__, items))
