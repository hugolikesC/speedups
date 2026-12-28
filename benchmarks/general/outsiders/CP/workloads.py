"""Read exact rows of a text stitch chart in display order."""

from random import Random


def label():
    return ("Scroll through overlapping windows of a full-width stitch chart",
            "Proofread every row of a swatch with trailing blanks trimmed")


def _chart(pick, height, trim):
    # Each course spans a band of diamonds. Spaces denote unworked stitches.
    radius = 5 + pick(5)
    columns = 5 + pick(3)
    period = 2 * radius + 1
    symbols = (b"X", b"+", b"O", b"#")
    lines = []
    for y in range(height):
        phase = y % period
        if phase == 0:
            band = tuple(symbols[pick(len(symbols))] for _ in range(columns))
        pad = abs(radius - phase)
        margin = b" " * pad
        width = period - 2 * pad
        line = b" ".join(margin + mark * width + margin for mark in band)
        lines.append(line.rstrip(b" ") if trim else line)
    return b"\n".join(lines) + b"\n"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    height = 216 + pick(48)
    chart = _chart(pick, height, False)
    # Reopen at a saved course and scroll by a few rows between redraws.
    top = pick(height - 8 - 8 * 5 + 1)
    ranks = []
    for _ in range(9):
        ranks.extend(range(top, top + 8))
        top += 1 + pick(5)

    short = 72 + pick(25)
    swatch = _chart(pick, short, True)
    return {"ordinary": ("line", chart, None, tuple(ranks)),
            "adverse": ("line", swatch, None, tuple(range(short)))}


def special(payload):
    """Validate constant row stride before using arithmetic row offsets."""
    op, source, _, ranks = payload
    if op != "line":
        raise ValueError("expected a line job")
    width = source.find(b"\n")
    if width < 0:
        return tuple(source if rank == 0 else None for rank in ranks)

    stride = width + 1
    separators = len(source) // stride
    # Check both placement and count. An extra LF could hide inside a row.
    if (source[width::stride] == b"\n" * separators
            and source.count(b"\n") == separators):
        return tuple(source[i * stride:i * stride + width] if i <= separators
                     else None for i in ranks)

    lines = source.split(b"\n")
    count = len(lines)
    return tuple(lines[i] if i < count else None for i in ranks)
