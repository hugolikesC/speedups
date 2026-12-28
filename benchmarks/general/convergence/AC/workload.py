"""Final horizontal smoothing state for each row of a grayscale image tile."""

from random import Random


def cases(seed):
    rand = Random(seed).random

    def pick(n):
        return int(rand() * n)

    # Entry x at state s takes the floor of their average.
    ramp = bytes(i // 2 for i in range(511))
    table = tuple(ramp[x:x + 256] for x in range(256))

    # Interpolate a shaded background between two rows of control points.
    # Flat rectangular overlays may be clipped by the image tile.
    width, height, step = 4096, 24, 64
    knots = tuple((16 + pick(224), 16 + pick(224)) for _ in range(width // step + 1))
    boxes = []
    for _ in range(32):
        x = pick(width + 256) - 256
        y = pick(height + 8) - 8
        stop = min(width, x + 32 + pick(352))
        boxes.append((max(0, x), stop, y, y + 3 + pick(14), pick(256)))

    rows = []
    for y in range(height):
        values = [(a * (height - 1 - y) + b * y) // (height - 1) for a, b in knots]
        pixels = bytearray()
        for left, right in zip(values, values[1:]):
            for offset in range(step):
                shade = left + (right - left) * offset // step
                pixels.append(shade + pick(5) - 2)
        for x0, x1, y0, y1, shade in boxes:
            if y0 <= y < y1 and x0 < x1:
                pixels[x0:x1] = bytes((shade,)) * (x1 - x0)
        rows.append((pick(256), bytes(pixels)))
    return {"grayscale-tile-boundary": (table, tuple(rows))}


def _carry(table, initial, pixels):
    if len(pixels) < 8:
        for x in pixels:
            initial = table[x][initial]
        return initial

    # Eight steps reduce the possible final values to at most two neighbors.
    a, b, c, d, e, f, g, h = pixels[-8:]
    total = a + 2*b + 4*c + 8*d + 16*e + 32*f + 64*g + 128*h
    low, remainder = divmod(total, 256)
    if not remainder:
        return low
    threshold = 256 - remainder
    end = len(pixels) - 8
    if a == b == c == d == e == f == g == h:
        # Here threshold equals h, so another h preserves it exactly.
        end = len(pixels.rstrip(pixels[-1:]))

    # Pull the test for the upper answer back through earlier pixels.
    for i in range(end - 1, -1, -1):
        threshold = 2 * threshold - pixels[i]
        if threshold <= 0:
            return low + 1
        if threshold > 255:
            return low
    return low + (initial >= threshold)


def special(label, table, histories):
    return tuple(_carry(table, initial, pixels) for initial, pixels in histories)
