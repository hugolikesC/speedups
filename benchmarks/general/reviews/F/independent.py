"""Ordered rectangle hit tests. Optionally pass a directory containing experiment.py."""

from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import sys


class Progressive:
    """Independent replay of first- or second-visit prefix indexing."""

    def __init__(self, rows, project, test, factory, *, first=False):
        self.rows, self.project, self.test = rows, project, test
        self.factory, self.index = factory, None
        self.limit = len(rows) if first else 0
        self.covered = 0

    def __call__(self, point):
        if self.index is not None:
            pos = self.index.get(point)
            if pos is not None:
                return pos
        for pos in range(self.covered, len(self.rows)):
            box = self.project(self.rows[pos])
            if pos < self.limit:
                if self.index is None:
                    self.index = self.factory()
                self.index.add(box, pos)
                self.covered += 1
            if self.test(box, point):
                self.limit = max(self.limit, pos + 1)
                return pos
        self.limit = len(self.rows)
        return None


def side(box, point, work):
    """Return the coordinate responsible for rejection, or 4 for a hit."""
    x, y = point
    if x < box[0]:
        work["cmp"] += 1
        return 0
    if x >= box[2]:
        work["cmp"] += 2
        return 2
    if y < box[1]:
        work["cmp"] += 3
        return 1
    work["cmp"] += 4
    return 3 if y >= box[3] else 4


def restrict(cell, box, reason, work):
    """Intersect with one sufficient rejection condition or the full winner."""
    if reason == 4:
        for j in (0, 1):
            cell[j] = max(cell[j], box[j])
            cell[j + 2] = min(cell[j + 2], box[j + 2])
        work["clip"] += 4
    elif reason < 2:
        cell[reason + 2] = min(cell[reason + 2], box[reason])
        work["clip"] += 1
    else:
        cell[reason - 2] = max(cell[reason - 2], box[reason])
        work["clip"] += 1


class Tiles:
    """Sparse 16-by-16 pixel bins. Always verify candidates in source order."""

    def __init__(self, rows, work):
        self.rows, self.work = rows, work
        self.bins = defaultdict(list)
        work["build"] += 1

    def add(self, box, pos):
        x0, y0, x1, y1 = box
        left, right = x0 // 16, (x1 - 1) // 16
        top, bottom = y0 // 16, (y1 - 1) // 16
        self.work["added"] += 1
        for r in range(top, bottom + 1):
            for c in range(left, right + 1):
                self.bins[r * 16 + c].append(pos)
                self.work["put"] += 1
        self.work["bins"] = len(self.bins)

    def get(self, point):
        x, y = point
        self.work["get"] += 1
        for pos in self.bins.get((y // 16) * 16 + x // 16, ()):
            self.work["retry"] += 1
            if side(self.rows[pos], point, self.work) == 4:
                return pos
        return None


def run(rows, points, mode, prefix=Progressive):
    w = Counter()
    active = saved = None

    def test(box, point):
        w["walk"] += 1
        reason = side(box, point, w)
        if active is not None:
            restrict(active, box, reason, w)
        return reason == 4

    def grid():
        return Tiles(rows, w)

    if mode == "eager":
        index = grid()
        for i, box in enumerate(rows):
            index.add(box, i)
        w["setup"] = len(rows)
        find = index.get
    elif mode in ("direct", "cell"):
        def find(point):
            return next((i for i, box in enumerate(rows) if test(box, point)), None)
    else:
        find = prefix(rows, lambda box: box, test, grid, first=mode == "first")

    replies = []
    for point in points:
        if saved is not None and side(saved, point, w) == 4:
            w["hits"] += 1
            pos = winner
        else:
            # After any indexed skip, a new cell could lack a necessary rejection.
            if mode == "cell" or (mode == "hybrid" and saved is None):
                active = [0, 0, 256, 256]
                w["cells"] += 1
            pos = find(point)
            if active is not None:
                saved, winner, active = active, pos, None
        replies.append((pos, None if pos is None else rows[pos]))
    del find
    w["tested"] = w["walk"] + w["retry"]
    w["bounds"] = w["cmp"] + w["clip"]
    return replies, w


def workloads(seed):
    r = Random(seed)
    def tiny(c):
        x, y = 16 * c + r.randrange(8), 16 * r.randrange(16) + r.randrange(8)
        return x, y, x + r.randint(1, 8), y + r.randint(1, 8)

    near = [tiny(r.randrange(6) + 10 * (i % 2)) for i in range(128)]
    near.extend(tuple([96, 96, 160, 160]) for _ in range(2))
    yield "near", near, [(112 + 8*i, r.randrange(105, 152)) for i in range(4)]

    roam = [tiny(r.randrange(1, 12)) for _ in range(128)]
    roam.extend((x, y, x+128, y+128) for y in (0, 128) for x in (0, 128))
    yield "roam", roam, [(8, 8), (201, 200), (207, 11), (8, 206)]

    dots = [(r.randint(116, 117), 112, r.randint(119, 120), r.randint(113, 124))
            for _ in range(128)]
    yield "crowded", dots, [(113, 125), (122, 124), (123, 125), (124, 126)]

    wide = [(r.randrange(8), r.randrange(8), r.randint(249, 256), r.randint(209, 224))
            for _ in range(128)]
    yield "wide", wide, [(20, 241), (128, 255), (200, 242), (100, 247)]

    mixed = []
    for _ in range(128):
        x, y = r.randrange(256), r.randrange(256)
        mixed.append((x, y, min(256, x + r.randint(1, 48)), min(256, y + r.randint(1, 48))))
    yield "mixed", mixed, [(r.randrange(256), r.randrange(256)) for _ in range(4)]


def verify(rows, points, original):
    expected = [next((i for i, (l, t, r, b) in enumerate(rows)
                      if l <= x < r and t <= y < b), None) for x, y in points]
    depths = sorted([0, 0] + [len(rows) if i is None else i + 1 for i in expected])
    walks = {"direct": sum(depths), "first": depths[-1], "second": sum(depths[-2:])}
    results = {}
    for mode in ("direct", "eager", "first", "second", "cell", "hybrid"):
        implementations = [Progressive]
        if original and mode in ("first", "second", "hybrid"):
            implementations.append(original)
        for implementation in implementations:
            replies, w = run(rows, iter(points), mode, implementation)
            if len(replies) != len(expected):
                raise AssertionError("wrong reply count")
            for (pos, item), want in zip(replies, expected):
                if (type(pos) is not type(want) or pos != want or
                        item is not (None if want is None else rows[want])):
                    raise AssertionError((mode, pos, want))
            if mode in results and w != results[mode]:
                raise AssertionError("prefix implementations disagree on work")
            if mode in walks and w["walk"] != walks[mode]:
                raise AssertionError("prefix depth formula failed")
            results[mode] = w
    return results


def boundaries(original):
    # Every ordered pair of nonempty rectangles on a 2 by 2 grid across tile edges.
    spans = ((15, 16), (16, 17), (15, 17))
    boxes = [(l, t, r, b) for l, r in spans for t, b in spans]
    corners = [(x, y) for x in (15, 16) for y in (15, 16)]
    for a in boxes:
        for b in boxes:
            pair = (a, tuple(list(b)))  # Equal rectangles still have separate identities.
            for p in corners:
                verify(pair, [p, *corners, (17, 16), (0, 255), p], original)
    verify((), corners, original)


def main(original=None):
    stats = defaultdict(Counter)
    boundaries(original)
    # A broad previous winner alone would incorrectly hide a new foreground hit.
    verify(((0, 0, 8, 8), (0, 0, 16, 16)), [(8, 7), (7, 7), (16, 16), (8, 7)], original)
    for seed in range(1201, 1217):
        for name, rows, points in workloads(seed):
            rows = tuple(rows)
            for horizon in (1, 2, 4):
                work = verify(rows, points[:horizon], original)
                if horizon == 4 or name == "near":
                    for mode, counts in work.items():
                        stats[name, horizon, mode].update(counts)
    fields = "setup walk retry tested cmp clip bounds build added put bins get cells hits".split()
    print("Sums over 16 scripts per row")
    print("case queries method", *fields)
    for key, counts in stats.items():
        print(*key, *(counts[field] for field in fields))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
        from experiment import Prefix
        main(Prefix)
    else:
        main()
