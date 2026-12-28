"""Fit upright museum collection images inside gallery panels."""


def label():
    return "Centering museum images in gallery panels"


def unique(seed, n):
    """Make catalogue rows from digitization batches and individual crops."""
    stations = ("6000x4000", "4032x3024", "4928x3264", "4000x6000",
                "3072x3072", "1280x960", "640x427", "320x240")
    panels = ("320x240", "480x320", "768x1024", "1280x720", "512x512")
    tags = "1116111381214578"
    rows = []
    for i in range(n):
        pixels = stations[(seed + i // 12) % len(stations)]
        if (seed + i) % 7 == 0:
            w = 320 + (79 * i + 103 * seed) % 4201
            h = 240 + (47 * i + 61 * seed) % 3001
            pixels = f"{w}x{h}"
        panel = panels[(seed + i + i // 12) % len(panels)]
        tag = tags[(3 * seed + i) % len(tags)]
        rows.append(f"{seed:010d}-{i + 1:04d} {pixels} {panel} {tag}")
    return tuple(rows)


def convert(item):
    """Return width x height and left and top offsets in whole pixels."""
    _, source, panel, tag = item.split()
    width, height = map(int, source.split("x"))
    box_w, box_h = map(int, panel.split("x"))
    if int(tag) >= 5:
        width, height = height, width

    if width > box_w or height > box_h:
        # Fit the limiting dimension and round the other to nearest, halves up.
        if width * box_h >= height * box_w:
            height = max(1, (height * box_w + width // 2) // width)
            width = box_w
        else:
            width = max(1, (width * box_h + height // 2) // height)
            height = box_h

    left = (box_w - width) // 2
    top = (box_h - height) // 2
    return f"{width}x{height}+{left}+{top}"


def fast(items):
    """Share layout decisions across different catalogue IDs in this batch."""
    n = len(items)
    if n < 2:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # Repeated full rows can also share the substring and orientation work.
    index = None
    if n >= 32 and len(set(items[:16] + items[-16:])) < 32:
        index = dict.fromkeys(items)

    normal, swapped = {}, {}
    results = []
    for item in index or items:
        # Skip the 15-character ID and space, then omit the space and tag.
        layout = item[16:-2]
        cache = swapped if item[-1] >= "5" else normal
        value = cache.get(layout)
        if value is None:
            value = cache[layout] = convert(item)
        results.append(value)

    if index is None:
        return tuple(results)
    index.update(zip(index, results))
    return tuple(map(index.__getitem__, items))
