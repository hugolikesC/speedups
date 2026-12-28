"""Locate the first text run on each requested line of a numbered print proof."""

from random import Random


LINES = 48
TOP = 600
PITCH = 140


def project(row):
    page, _, baseline, _, adjustment = row
    return page * LINES + 1 + (baseline + adjustment - TOP) // PITCH


def special(rows, requests):
    first = {}
    remember = first.setdefault
    for i, (page, _, baseline, _, adjustment) in enumerate(rows):
        remember(page * LINES + 1 + (baseline + adjustment - TOP) // PITCH, i)
    return tuple(first.get(number, -1) for number in requests)


def _proof(pick, double_spaced):
    pages = 11 + pick(2)
    rows = []
    for page in range(pages):
        band = 0
        while band < LINES:
            # An occasional line is moved down into the next band during proofing.
            move = 0 < band < LINES - 1 and pick(20) == 0
            adjustment = PITCH if move else 0
            baseline = TOP + PITCH * band + 100
            # The running heading has two runs. Body text may change face in line.
            parts = 2 if band == 0 else 1 + pick(3)
            x = 720
            remaining = 3240 + pick(1441)
            for left in range(parts, 0, -1):
                width = remaining if left == 1 else remaining // 4 + pick(remaining // 3)
                rows.append((page, x, baseline, width, adjustment))
                remaining -= width
                x += width
            band += 2 if double_spaced or move else 1

    # A heading check and one stale note from a longer draft.
    notes = [1, pages * LINES + 1 + pick(LINES)]
    if double_spaced:
        # Recheck scattered old references after a change of spacing.
        for page in range(pages):
            for quarter in range(4):
                notes.append(page * LINES + 12 * quarter + 1 + pick(12))
    else:
        # Several annotations often concern the same short passage.
        for _ in range(12):
            start = 1 + pick(pages * LINES - 5)
            notes.extend(start + pick(6) for _ in range(4))
    return tuple(rows), tuple(notes)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _proof(pick, False), "adverse": _proof(pick, True)}
