"""Compare fixed and changing increments in sums over rows of panels.

An update can use the old or new gap. Rebinding n changes later arithmetic
while the range still takes its length from the original argument.
"""


def fixed(n, span, gap, rows, advance):
    total = 0
    for t in range(n):
        total += (span + gap) * rows
        span += advance
        gap -= 1
        rows += 2
    return total


def old_gap(n, span, gap, rows, change):
    total = 0
    for t in range(n):
        total += (span + gap) * rows
        span += gap
        gap -= change
        rows += 2
    return total


def new_gap(n, span, gap, rows, change):
    total = 0
    for t in range(n):
        total += (span + gap) * rows
        gap -= change
        span += gap
        rows += 2
    return total


def both_edges(n, left, right, gap, change):
    total = 0
    for t in range(n):
        total += (left + right) * gap
        left -= gap
        gap += change
        right += gap
    return total


def fixed_count(n, span, gap, rows):
    total = 0
    for t in range(n):
        total -= (span - gap) * rows
        span -= n
        gap += 1
        rows -= 2
    return total


def remaining(n, span, gap, rows):
    total = 0
    for t in range(n):
        total -= (span - gap) * rows
        span -= n
        n -= 1
        gap += 1
        rows -= 2
    return total


def growing(n, span, gap, rows):
    total = 0
    for t in range(n):
        total -= (span - gap) * rows
        n += 1
        span += n
        gap += 1
        rows -= 2
    return total


def cases():
    return (
        (fixed, (419, 250, 20, 3, 20), {}),
        (fixed, (525, 30, -7, 4, -2), {}),
        (fixed, (411, 8, 7, 5), {"advance": 0.5}),
        (old_gap, (419, 250, 20, 3, 1), {}),
        (new_gap, (419, 250, 20, 3, 1), {}),
        (old_gap, (513, 12, 0, 5, -3), {}),
        (new_gap, (513, 12, 0, 5, -3), {}),
        (old_gap, (0, None, None, None, None), {}),
        (new_gap, (1, 3, 4, 5, None), {}),
        (both_edges, (385, 17, -17, 0, 4), {}),
        (both_edges, (600, 125, 45, 20, -2), {}),
        (both_edges, (401, 2, 5, 8, "1"), {}),
        (fixed_count, (501, 200000, 3, 1200), {}),
        (remaining, (501, 200000, 3, 1200), {}),
        (growing, (501, 200000, 3, 1200), {}),
        (remaining, (3, 10, 0, 6), {}),
        (growing, (3, 10, 0, 6), {}),
        (remaining, (-5, 10, 0, 6), {}),
        (growing, (420.0, 15, 4, 2), {}),
        (remaining, (), {"rows": 7, "n": 640, "gap": -8, "span": 11}),
    )
