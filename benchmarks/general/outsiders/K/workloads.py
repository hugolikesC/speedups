"""Elevation ranges for a moving grid of terrain cells."""

from random import Random
from struct import Struct


_COLUMNS = 20
_HEIGHT = 12


def label():
    return (
        "Pan across a terrain preview with overlapping cells",
        "Jump between separate bookmarked plots on the same terrain",
    )


def cases(seed):
    """Use one synthetic elevation field and two paths through it."""
    draw = Random(seed).random
    phase_x = int(draw() * 128)
    phase_y = int(draw() * 72)
    datum = int(draw() * 81) - 40
    pack = Struct(">8h").pack

    def height(x, y):
        a = abs((x + 2 * y + phase_x) % 128 - 64)
        b = abs((3 * y - x + phase_y) % 72 - 36)
        return 5 * a - 4 * b - 80 + int(draw() * 7) - 3

    # Each cell covers four samples across and two down, all in centimetres.
    terrain = []
    for y in range(3 * _HEIGHT):
        cells = []
        for x in range(4 * _COLUMNS):
            values = (height(4*x + dx, 2*y + dy) for dy in (0, 1) for dx in range(4))
            cells.append(pack(*values))
        terrain.append(b"".join(cells))

    def view(x, y):
        left = 16 * x
        right = left + 16 * _COLUMNS
        return datum, b"".join(line[left:right] for line in terrain[y:y+_HEIGHT])

    origin = (_COLUMNS, _HEIGHT)
    x, y = origin
    pan = [view(x, y)]
    for _ in range(11):
        x += 1 + int(draw() * 3)
        y += int(draw() * 3) - 1
        pan.append(view(x, y))

    plots = [(x * _COLUMNS, y * _HEIGHT) for y in range(3) for x in range(4)]
    plots.remove(origin)
    jumps = [view(*origin)]
    while plots:
        jumps.append(view(*plots.pop(int(draw() * len(plots)))))
    return {"ordinary": ("signal", tuple(pan)), "adverse": ("signal", tuple(jumps))}


def _decode(layout, data, datum):
    for samples in layout.iter_unpack(data):
        yield min(samples) - datum, max(samples) - datum


def _overlap(layout, data, datum, old, previous):
    """Propose a displacement using two cells, then verify every copied strip."""
    width = layout.size
    height = len(data) // (width * _COLUMNS)
    middle = (height // 2) * _COLUMNS + _COLUMNS // 2
    at = middle * width
    found = old.find(data[at:at + 2*width])
    if found < 0 or found % width:
        return tuple(_decode(layout, data, datum))
    source = found // width
    dy = source // _COLUMNS - height // 2
    dx = source % _COLUMNS - _COLUMNS // 2
    left = max(0, -dx)
    right = min(_COLUMNS, _COLUMNS - dx)
    shift = source - middle
    output = []
    cursor = 0
    for y in range(max(0, -dy), min(height, height - dy)):
        first = y * _COLUMNS + left
        after = y * _COLUMNS + right
        start, stop = first * width, after * width
        if old.startswith(data[start:stop], (first + shift) * width):
            if start > cursor:
                output.extend(_decode(layout, data[cursor:start], datum))
            output.extend(previous[first + shift:after + shift])
            cursor = stop
    if cursor < len(data):
        output.extend(_decode(layout, data[cursor:], datum))
    return tuple(output)


def special(payload):
    """Produce complete ordered reports using only the preceding viewport."""
    kind, frames = payload
    if kind != "signal":
        raise ValueError(kind)
    layout = Struct(">8h")
    stride = _COLUMNS * layout.size
    replies = []
    old_datum = None
    old = b""
    previous = ()
    for datum, data in frames:
        if datum == old_datum and data == old:
            values = previous
        elif datum != old_datum or len(data) != len(old) or len(data) % stride:
            values = tuple(_decode(layout, data, datum))
        else:
            values = _overlap(layout, data, datum, old, previous)
        replies.append(values)
        old_datum, old, previous = datum, data, values
    return tuple(replies)
