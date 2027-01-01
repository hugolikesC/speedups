"""Count rows of an ASCII event log that are already in chronological order.

Each row lists integer offsets in milliseconds from a batch reference time.
Offsets can be negative. A row counts when its values never decrease, so
ties and single events qualify. Blank lines are ignored.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    lines = []
    for _ in range(n):
        offset = rng.randint(-55, 30)
        fields = []
        for _ in range(rng.randint(1, 8)):
            offset += rng.randint(0, 8)
            # Clock jitter can reverse the order of closely spaced events.
            fields.append(str(offset + rng.randint(-3, 3)))
        separator = rng.choice((" ", " ", "\t"))
        lines.append(separator.join(fields))
    return ("\n".join(lines),)


def total(text):
    ordered = 0
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        offsets = map(int, fields)
        if all(left <= right for left, right in pairwise(offsets)):
            ordered += 1
    return ordered


def check(text):
    ordered = 0
    for line in text.splitlines():
        row = [int(field) for field in line.split()]
        if row and row == sorted(row):
            ordered += 1
    return ordered
