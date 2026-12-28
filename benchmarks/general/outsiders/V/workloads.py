"""Left-to-right ink masks from scan lines of a print calibration sheet."""

from random import Random


def label():
    return ("Ink masks for a chart of antialiased registration marks",
            "Ink masks for a scanned stochastic halftone gradient")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    width, height = 384, 32

    # One registration mark per 32-pixel cell. Horizontal coordinates use
    # eighths of a pixel so that an edge can cover only part of a pixel.
    paper = pick(16)
    marks = []
    for cell in range(width // 32):
        center = (32 * cell + 16) * 8 + pick(8)
        radius = 32 + pick(49)
        slope = pick(5) - 2
        top, bottom = pick(7), height - pick(7)
        marks.append((center, radius, slope, top, bottom, 205 + pick(51)))

    chart = []
    for y in range(height):
        line = bytearray([paper]) * width
        for center, radius, slope, top, bottom, ink in marks:
            if top <= y < bottom:
                x = center + slope * (y - height // 2)
                first, a = divmod(x - radius, 8)
                last, b = divmod(x + radius, 8)
                line[first] = paper + ((ink - paper) * (8 - a) + 4) // 8
                line[first+1:last] = bytes([ink]) * (last - first - 1)
                line[last] = paper + ((ink - paper) * b + 4) // 8
        chart.append(bytes(line))

    # A second print test grades dot density from left to right. Vary
    # the scanned tone of each dot and model horizontal optical blur.
    gradient = []
    density = tuple(10 + 80 * x // (width - 1) for x in range(width))
    for _ in range(height):
        raw = [219 + pick(37) if pick(100) < d else pick(25) for d in density]
        padded = [raw[0]] + raw + [raw[-1]]
        gradient.append(bytes((a + 2*b + c + 2) // 4
                              for a, b, c in zip(padded, raw, padded[2:])))

    return {"ordinary": ("light", tuple(chart)),
            "adverse": ("light", tuple(gradient))}


def special(payload):
    """Apply two-threshold hysteresis using one carry per pixel."""
    tag, lines = payload
    if tag != "light":
        raise ValueError("expected the two-threshold operation")
    table = bytes(88) + bytes([254]) * 80 + bytes([255]) * 88
    answers = []
    width = -1
    for line in lines:
        n = len(line)
        if n != width:
            width = n
            ones = int.from_bytes(b"\x01" * n, "little")
        x = int.from_bytes(line.translate(table), "little")
        # Byte sums are 1, 255 or 256 before the incoming carry. Extract
        # each carry at the low bit of the next byte, including the last.
        carries = (x + ones) ^ x ^ ones
        answers.append(((carries >> 8) & ones).to_bytes(n, "little"))
    return tuple(answers)
