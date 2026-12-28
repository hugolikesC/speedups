"""Faceted counts for a photo library's compact contact sheet metadata."""

from operator import add
from random import Random


_BLOCK = 3 * 256


def _counts(column):
    bins = (column.count(0), column.count(1), column.count(2),
            column.count(3), column.count(4), column.count(5))
    return bins + (len(column) - sum(bins),)


def scan(data):
    """Count every available field, including fields of a partial final record."""
    complete, extra = divmod(len(data), 3)
    return complete, extra, (_counts(data[::3]), _counts(data[1::3]), _counts(data[2::3]))


def merge(a, b):
    """Concatenate summaries. The left tail shifts all right-hand columns."""
    carry, extra = divmod(a[1] + b[1], 3)
    right = b[2]
    columns = tuple(tuple(map(add, a[2][j], right[(j - a[1]) % 3]))
                    for j in range(3))
    return a[0] + b[0] + carry, extra, columns


def _revise(counts, old, new):
    if old == new:
        return counts
    return tuple(total - removed + added
                 for total, removed, added in zip(counts, _counts(old), _counts(new)))


class _Sheet:
    def __init__(self):
        self.size = -1

    def apply(self, data):
        if len(data) != self.size:
            self.size = len(data)
            self.blocks = [data[p:p + _BLOCK] for p in range(0, self.size, _BLOCK)]
            self.answer = scan(data)
            return self.answer

        removed, added = [], []
        for i, block in enumerate(self.blocks):
            start = i * _BLOCK
            if data.startswith(block, start):
                continue
            replacement = data[start:start + _BLOCK]
            self.blocks[i] = replacement
            removed.append(block)
            added.append(replacement)

        if not added:
            return self.answer
        if 2 * len(added) >= len(self.blocks):
            self.answer = scan(data)
        else:
            # Each block begins at a rating. Only the last can be incomplete.
            old, new = b"".join(removed), b"".join(added)
            complete, extra, columns = self.answer
            revised = tuple(_revise(columns[j], old[j::3], new[j::3]) for j in range(3))
            self.answer = complete, extra, revised
        return self.answer


def special():
    return _Sheet()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Capture order within each of seven days of landscape photography.
    days = []
    sheet = bytearray()
    for _ in range(7):
        start = len(sheet) // 3
        for _ in range(1300 + pick(801)):
            stars = 1 + pick(5) if pick(8) == 0 else 0
            sheet.extend((stars, 0, 0))
        days.append((start, len(sheet) // 3))

    snapshots = [b"", bytes(sheet)]  # Empty catalog, then the camera import.

    def review(index, selected):
        p = 3 * index
        stars = pick(6)
        sheet[p] = stars
        sheet[p + 1] = 1 + pick(5) if stars >= 3 else 0
        if stars <= 1:
            sheet[p + 2] = 1  # rejected
        elif stars <= 3:
            sheet[p + 2] = 2  # on hold
        else:
            sheet[p + 2] = 3  # selected
            selected.append(p)

    for start, end in days:
        selected = []
        morning_end = start + 64 + pick(149)
        evening_start = end - 64 - pick(149)
        for index in range(start, morning_end):
            review(index, selected)
        snapshots.append(bytes(sheet))

        # A midday check can leave the entire sheet unchanged.
        for _ in range(pick(5)):
            review(morning_end + pick(evening_start - morning_end), selected)
        snapshots.append(bytes(sheet))

        for index in range(evening_start, end):
            review(index, selected)
        snapshots.append(bytes(sheet))

        # Close the review by marking the selected images edited or exported.
        for p in selected:
            if sheet[p + 2] == 3:
                sheet[p + 2] = 4 + pick(2)
        snapshots.append(bytes(sheet))

    return {"Photo library review by capture day": tuple(snapshots)}
