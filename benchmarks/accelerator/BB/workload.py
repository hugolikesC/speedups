"""Preflight figure and caption placements in paginated print editions."""

from heapq import heapify, heappop, heapreplace
from random import Random


_STYLE = ("visible", "below", "beside", "leading", "gap")
_HOUSE = (1, 52, 16, 11, 5)
_FIGURES = 32
_GRID = 12
_COUNT = 8


def label():
    return "Figure caption pagination review"


def k():
    return _COUNT


def score(item, read):
    """Vertical shortage in points at one proposed page break."""
    figure = str(item & 31)
    height = read("art_" + figure)
    if read("visible"):
        cells = read("text_" + figure)
        if cells:
            side = read("side_" + figure)
            columns = read("beside" if side else "below")
            caption = ((cells + columns - 1) // columns) * read("leading")
            if side:
                height = max(height, caption)
            else:
                height += read("gap") + caption
    return height - _GRID * (item >> 5)


def post(value):
    """Signed number of whole body lines that must be freed."""
    return (value + _GRID - 1) // _GRID


def _figure(pick, i):
    text = 0 if pick(8) == 0 else 32 + pick(174)
    return (("art_%d" % i, 72 + pick(175)), ("text_%d" % i, text),
            ("side_%d" % i, int(pick(3) == 0)))


def _library(pick):
    fields = list(zip(_STYLE, _HOUSE))
    for i in range(_FIGURES):
        fields.extend(_figure(pick, i))
    return tuple(fields)


def _placements(pick, figures, editions):
    # Editions share most paragraphs. Short inserts before a figure can
    # change the number of free body lines at that position.
    space = [(i, 6 + pick(21)) for i in figures]
    items = []
    for _ in range(editions):
        for i, base in space:
            free = base + (pick(9) - 4 if pick(3) else 0)
            items.append(32 * free + i)
    return tuple(items)


def _editing(pick):
    initial = _library(pick)
    book = _placements(pick, range(20), 9)
    frames = []
    for session in range(4):
        # Caption edits leave the proposed body breaks in place until reflow.
        frames.append((tuple(zip(_STYLE, _HOUSE)) if session else (), book))
        i = pick(20)
        text, side = "text_%d" % i, "side_%d" % i
        length = 38 + pick(145)
        frames.append((((text, length),), book))
        frames.append((((text, length + 1 + pick(6)),), book))
        frames.append(((), book))
        frames.append((((side, 1),), book))
        frames.append(((("art_%d" % pick(20), 100 + pick(190)),), book))
        frames.append((((side, 0), (text, length)), book))
        if session < 3:
            # Briefly switch to a narrower supplement, then proof it without
            # captions. Its figure slots are disjoint from the main book.
            insert = _placements(pick, range(20, 32), 6 + pick(5))
            narrow = (1, 34 + pick(7), 10 + pick(4), 12 + pick(3), 6)
            changes = tuple(zip(_STYLE, narrow)) + _figure(pick, 20 + pick(12))
            frames.append((changes, insert))
            frames.append(((("visible", 0),), insert))
    return initial, tuple(frames)


def _export_queue(pick):
    initial = _library(pick)
    frames = []
    for _ in range(32):
        # Import a different booklet into the figure palette on each export.
        order = list(range(_FIGURES))
        for j in range(len(order) - 1, 0, -1):
            other = pick(j + 1)
            order[j], order[other] = order[other], order[j]
        figures = order[:16 + pick(9)]
        style = (int(pick(6) != 0), 34 + pick(31), 10 + pick(15),
                 9 + pick(6), 3 + pick(6))
        changes = list(zip(_STYLE, style))
        for i in figures:
            changes.extend(_figure(pick, i))
        items = _placements(pick, figures, 6 + pick(5))
        frames.append((tuple(changes), items))
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _editing(pick), "adverse": _export_queue(pick)}


def _first(items, lines):
    # The remainder of a packed key always recovers the position, including
    # for negative keys. Smallest key means greatest shortage, then first ID.
    n = len(items)
    heap = [((item >> 5) - lines[item & 31]) * n + i
            for i, item in enumerate(items)]
    heapify(heap)
    best = [heappop(heap) for _ in range(_COUNT)]
    return tuple(v % n for v in best), best[-1]


def _plan(items):
    # Changing one figure shifts every key in its group by the same amount.
    n = len(items)
    groups = [[] for _ in range(_FIGURES)]
    for i, item in enumerate(items):
        groups[item & 31].append((item >> 5) * n + i)
    heads = []
    steps = [0] * n
    for figure, values in enumerate(groups):
        if not values:
            continue
        values.sort()
        heads.append((figure, values[0]))
        for left, right in zip(values, values[1:_COUNT]):
            steps[left % n] = right - left
    return heads, steps


def _refresh(items, lines, previous):
    if previous is None:
        answer, bound = _first(items, lines)
        return lines, answer, bound, None
    old, answer, bound, plan = previous
    if lines == old:
        return previous
    if plan is None:
        plan = _plan(items)

    n = len(items)
    heads, steps = plan
    for figure, first in heads:
        if lines[figure] != old[figure]:
            # A group entirely below the page in both versions is harmless.
            if first - max(lines[figure], old[figure]) * n <= bound:
                break
    else:
        return lines, answer, bound, plan

    heap = [first - lines[figure] * n for figure, first in heads]
    heapify(heap)
    result = []
    for _ in range(_COUNT):
        bound = heap[0]
        position = bound % n
        result.append(position)
        delta = steps[position]
        if delta:
            heapreplace(heap, bound + delta)
        else:
            heappop(heap)
    return lines, tuple(result), bound, plan


def special(payload):
    """Keep figure line counts and promote a revisited layout to a merge plan."""
    initial, frames = payload
    fields = dict(initial)
    lines = None
    views = {}
    results = []
    for changes, items in frames:
        fields.update(changes)
        if lines is None or any(name in _STYLE for name, _ in changes):
            lines = tuple(post(score(i, fields.__getitem__)) for i in range(_FIGURES))
        elif changes:
            revised = list(lines)
            for name, _ in changes:
                i = int(name.split("_")[1])
                revised[i] = post(score(i, fields.__getitem__))
            lines = tuple(revised)
        # A mutable cell gives one lookup by the full ordered tuple.
        cell = views.setdefault(items, [None])
        cell[0] = _refresh(items, lines, cell[0])
        results.append(cell[0][1])
    return tuple(results)
