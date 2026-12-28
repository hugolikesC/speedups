"""Detail warnings for a monochrome pixel editor."""

from functools import lru_cache
from random import Random


_WIDTH = 48
_HEIGHT = 32
_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def label():
    return ("Detail warnings while painting clouds on a monochrome landscape",
            "Detail warnings during a full-image brightness sweep")


def _busy(row):
    if not row.strip(b"\x00\xff"):
        edges = row.count(b"\x00\xff") + row.count(b"\xff\x00")
        return 255 * edges >= 80 * (len(row) - 1)
    # A grayscale source may contain intermediate pixel values.
    total = sum(abs(a - b) for a, b in zip(row, row[1:]))
    return total >= 80 * (len(row) - 1)


def special(payload):
    tag, initial, frames = payload
    if tag != "sensor":
        raise ValueError(tag)
    classify = lru_cache(maxsize=128)(_busy)
    flags = list(map(classify, initial))
    count = sum(flags)
    replies = []
    for edits, threshold in frames:
        for i, pixels in edits:
            flag = classify(pixels)
            count += flag - flags[i]
            flags[i] = flag
        replies.append(count >= threshold)
    return tuple(replies)


def _landscape(draw):
    peak, slope = 10 + draw(24), 3 + draw(5)
    bend = 12 + draw(25)
    hill = 105 + draw(32)
    image = []
    for y in range(_HEIGHT):
        line = []
        for x in range(_WIDTH):
            if y < 12 + abs(x - peak) // slope:
                gray = 255
            elif y < 23 + abs(x - bend) // 6:
                gray = hill + (x - peak) // 2
            else:
                gray = 0
            line.append(gray)
        image.append(line)
    return image


def _render(image, bias):
    return tuple(bytes(255 if gray + bias >= 16 * _BAYER[y % 4][x % 4] + 8 else 0
                       for x, gray in enumerate(line))
                 for y, line in enumerate(image))


def _paint(image, draw):
    initial = previous = _render(image, 0)
    frames = [((), _HEIGHT // 2)]
    for height in (4, 9, 6):
        gray = 130 + draw(56)
        left = 4 + draw(12)
        for j in range(5):
            cx = left + j * 6
            cy = height + draw(3) - 1
            # Stamp a solid gray ellipse before dithering the preview.
            for y in range(cy - 2, cy + 3):
                for x in range(max(0, cx - 5), min(_WIDTH, cx + 6)):
                    if 4 * (x - cx)**2 + 25 * (y - cy)**2 <= 100:
                        image[y][x] = gray
            current = _render(image, 0)
            edits = tuple((i, row) for i, row in enumerate(current) if row != previous[i])
            frames.append((edits, _HEIGHT // 2))
            previous = current
    return "sensor", initial, tuple(frames)


def _sweep(image):
    initial = _render(image, -112)
    frames = [((), _HEIGHT // 2)]
    for bias in range(-96, 129, 16):
        # The renderer sends the complete raster for each global change.
        frames.append((tuple(enumerate(_render(image, bias))), _HEIGHT // 2))
    return "sensor", initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"ordinary": _paint(_landscape(draw), draw),
            "adverse": _sweep(_landscape(draw))}
