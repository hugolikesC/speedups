"""Locate changed pixels in a proof on the sheets of a folded book."""

_PAGE_PIXELS = 393_216


def label():
    return "Locate proof differences on folded book sheets"


def make(seed, n, k):
    """Emit distinct pixel addresses across a selection of consecutive pages."""
    if not n:
        return ()
    pixel, first_page = divmod(seed, 4096)
    return tuple(
        (first_page + i % k) * _PAGE_PIXELS + (pixel + 511 * i) % _PAGE_PIXELS
        for i in range(n)
    )


def prepare(item):
    """Convert a pixel address into a zero-based reading order page."""
    return item // _PAGE_PIXELS


def finish(value):
    """Describe the position seen when looking at the printed face."""
    section, position = divmod(value, 16)
    distance = min(position, 15 - position)
    sheet = distance // 2 + 1
    face = "back" if distance % 2 else "front"
    half = "left" if position % 2 else "right"
    return f"Section {section + 1}, sheet {sheet}, {face} {half}"


def fast(items):
    """Reuse page labels and the two independent parts of each label."""
    labels = {}
    headers = {}
    placements = [None] * 16
    output = []
    for item in items:
        page = item // _PAGE_PIXELS
        text = labels.get(page)
        if text is None:
            section = page >> 4
            header = headers.get(section)
            if header is None:
                header = headers[section] = f"Section {section + 1}, "

            position = page & 15
            placement = placements[position]
            if placement is None:
                distance = position if position < 8 else 15 - position
                face = "back" if distance & 1 else "front"
                half = "left" if position & 1 else "right"
                placement = f"sheet {distance // 2 + 1}, {face} {half}"
                placements[position] = placement
            text = labels[page] = header + placement
        output.append(text)
    return tuple(output)
