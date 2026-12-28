"""Outgoing ink carry for horizontal strips of a monochrome raster."""

from random import Random


def cases(seed):
    # One dot consumes 255 units. Pure white discards any pending fraction.
    states = bytes(range(255))
    table = (bytes(255),) + tuple(states[p:] + states[:p] for p in range(1, 256))
    draw = Random(seed).random

    def pick(count):
        return int(draw() * count)

    # A shaded print sample with three thin white rectangular outlines.
    width, height = 384, 96
    light, dark = 16 + pick(48), 200 + pick(56)
    ramp = tuple(light + (dark - light) * x // (width - 1) for x in range(width))
    outlines = []
    for _ in range(3):
        w, h = 22 + pick(52), 12 + pick(23)
        x, y = pick(width - w + 1), pick(height - h + 1)
        outlines.append((x, y, x + w - 1, y + h - 1))

    histories = []
    for y in range(height):
        incoming = pick(255)
        shade = 22 * y // (height - 1) - 11
        row = bytearray(min(255, tone + shade + pick(5) - 2) for tone in ramp)
        for left, top, right, bottom in outlines:
            if y == top or y == bottom:
                row[left:right + 1] = bytes(right - left + 1)
            elif top < y < bottom:
                row[left] = row[right] = 0
        histories.append((incoming, bytes(row)))
    return {"Ink carry across monochrome raster strips": (table, tuple(histories))}


def special(label, table, histories):
    """Return the carry at the right boundary of every row in input order."""
    unit = len(table[0])
    read = int.from_bytes
    result = []
    for incoming, row in histories:
        start = row.rfind(0) + 1
        # In base 256 each digit has weight 1 modulo the 255-unit dot.
        if start:
            result.append(read(row[start:], "little") % unit)
        else:
            residue = read(row, "little") % unit
            result.append((incoming + residue) % unit)
    return tuple(result)
