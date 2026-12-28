"""Live previews of top-aligned badges above a bar chart."""

from random import Random


def label():
    return ("Place badges above a weekly chart as hourly bars change",
            "Preview badges over a crowded one-day promotion chart")


def _chart(pick, days, promotion):
    def clearance(i):
        if promotion:
            return pick(9)
        if 8 <= i % 24 < 21:
            return 2 + pick(12)
        return 11 + pick(13)

    columns = 24 * days
    initial = tuple(clearance(i) for i in range(columns))
    previews = []
    for j in range(56):
        day = j % days
        span = 10 + pick(11)
        left = day * 24 + pick(25 - span)
        height, width = 2 + pick(5), 4 + pick(5)
        previews.append((left, left + span, height, width))

    edits = []
    for _ in range(48):
        i = pick(columns)
        edits.append((i, clearance(i)))
    return "booking", initial, tuple(previews), tuple(edits)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _chart(pick, 7, False),
            "adverse": _chart(pick, 1, True)}


def _starts(clear, width):
    """One bit per left edge where a full run of the required width fits."""
    span = 1
    while span < width and clear:
        shift = min(span, width - span)
        clear &= clear >> shift
        span += shift
    return clear


def _refresh(groups, clear, answers):
    changed = False
    for group in groups:
        width, previous, windows = group
        starts = _starts(clear, width)
        delta = previous ^ starts
        if not delta:
            continue
        group[1] = starts
        for j, allowed in windows:
            if delta & allowed:
                fits = starts & allowed
                left = (fits & -fits).bit_length() - 1 if fits else None
                if left != answers[j]:
                    answers[j] = left
                    changed = True
    return changed


def special(payload):
    """Maintain one clearance bitmap per requested badge height."""
    kind, initial, rows, edits = payload
    if kind != "booking":
        raise ValueError("expected a clearance chart")
    cells = list(initial)
    answers = [None] * len(rows)
    sizes = {}
    for j, (a, b, height, width) in enumerate(rows):
        count = b - a - width + 1
        if count > 0:
            allowed = ((1 << count) - 1) << a
            by_width = sizes.setdefault(height, {})
            by_width.setdefault(width, []).append((j, allowed))

    layers = []
    for height, by_width in sizes.items():
        clear = sum(1 << i for i, space in enumerate(cells) if space >= height)
        groups = [[width, 0, windows] for width, windows in by_width.items()]
        _refresh(groups, clear, answers)
        layers.append([height, clear, groups])

    frame = tuple(answers)
    frames = [frame]
    for i, space in edits:
        old = cells[i]
        if space != old:
            cells[i] = space
            low, high = (old, space) if old < space else (space, old)
            changed = False
            for layer in layers:
                if low < layer[0] <= high:
                    layer[1] ^= 1 << i
                    if _refresh(layer[2], layer[1], answers):
                        changed = True
            if changed:
                frame = tuple(answers)
        frames.append(frame)
    return tuple(frames), tuple(cells)
