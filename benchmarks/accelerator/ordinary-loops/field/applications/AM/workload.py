"""Count the lines needed for an ordered list of catalogue labels.

Widths are measured in monospaced character cells. Each label fits on
one line and must stay intact. Adjacent labels on the same line need
one blank cell between them. The answer is the minimum number of lines
that preserve the given order, with zero lines for an empty list.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    columns = rng.choice((24, 32, 40, 60, 80))
    # Most labels are short codes. Some include a longer description.
    widths = [
        rng.randint(1, 12) if rng.randrange(8) else rng.randint(13, columns)
        for _ in range(n)
    ]
    return widths, columns


def total(widths, columns):
    # Filling the current line leaves the shortest possible suffix to lay out.
    lines = 0
    used = 0
    for width in widths:
        if lines == 0 or used + 1 + width > columns:
            lines += 1
            used = width
        else:
            used += 1 + width
    return lines


def check(widths, columns):
    """Try every possible final line for each prefix of the list."""
    best = [0]
    for end in range(1, len(widths) + 1):
        fewest = end
        cells = 0
        for start in range(end - 1, -1, -1):
            cells += widths[start]
            gaps = end - start - 1
            if cells + gaps > columns:
                break
            fewest = min(fewest, best[start] + 1)
        best.append(fewest)
    return best[-1]
