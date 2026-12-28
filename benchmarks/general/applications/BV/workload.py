"""Rating and color histograms for complete photo metadata snapshots."""

from operator import add
from random import Random


_NAME = "Photo library ratings and color labels"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    snapshots = []
    grades = (0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 5)
    colors = ((0,), (1,), (1, 2), (2, 4), (3, 4, 5), (3, 5))
    for _ in range(5):
        # Open another shoot. Some files already have imported metadata.
        photos = bytearray()
        for _ in range(3400 + pick(3101)):
            photos.append(0 if pick(5) else 1 + pick(5))
            photos.append(0 if pick(6) else 1 + pick(5))
        snapshots.append(bytes(photos))

        # A review pass replaces ratings, then an editor assigns work queues.
        for i in range(0, len(photos), 2):
            photos[i] = grades[pick(len(grades))]
        snapshots.append(bytes(photos))
        for i in range(0, len(photos), 2):
            choices = colors[photos[i]]
            photos[i + 1] = choices[pick(len(choices))]
        snapshots.append(bytes(photos))

        # Switch to a collection containing only four- and five-star photos.
        selected = bytearray()
        for i in range(0, len(photos), 2):
            if photos[i] >= 4:
                selected.extend(photos[i:i + 2])
        snapshots.append(bytes(selected))
    return {_NAME: tuple(snapshots)}


def _hist(column):
    # Codes above five share an unsupported-value bin.
    counts = tuple(map(column.count, range(6)))
    return counts + (len(column) - sum(counts),)


def scan(data):
    """Count complete pairs and retain the last byte for realignment."""
    # A rating counts only when at least one byte follows it.
    return (len(data), _hist(data[:-1:2]), _hist(data[1::2]),
            data[-1] if data else None)


def merge(a, b):
    """Combine two adjacent summaries in their original byte order."""
    m, stars, labels, last = a
    n, more_stars, more_labels, end = b
    if not n:
        return a
    if not m:
        return b
    if m % 2 == 0:
        return (m + n, tuple(map(add, stars, more_stars)),
                tuple(map(add, labels, more_labels)), end)

    # The left fragment's pending rating takes the first byte on the right
    # as its color. All the right fragment's field roles are reversed.
    ratings = list(map(add, stars, more_labels))
    colors = list(map(add, labels, more_stars))
    ratings[min(last, 6)] += 1
    if n % 2:
        colors[min(end, 6)] += 1
    else:
        ratings[min(end, 6)] -= 1
    return m + n, tuple(ratings), tuple(colors), end


class _Dashboard:
    __slots__ = ("ratings", "labels", "rating_counts", "label_counts")

    def __init__(self):
        self.ratings = self.labels = b""
        self.rating_counts = self.label_counts = (0,) * 7

    def apply(self, data):
        ratings = data[:-1:2]
        labels = data[1::2]
        if ratings != self.ratings:
            self.rating_counts = _hist(ratings)
            self.ratings = ratings
        if labels != self.labels:
            self.label_counts = _hist(labels)
            self.labels = labels
        return len(data), self.rating_counts, self.label_counts, data[-1] if data else None


def special():
    return _Dashboard()
