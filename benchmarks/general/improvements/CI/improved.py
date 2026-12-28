"""Threshold decisions with deferred writes and a demand-driven score frontier."""

from itertools import filterfalse, islice
from operator import sub


def _breaks(widths):
    left = 25
    breaks = 0
    for width in widths:
        left -= width + 1
        if left < 0:
            breaks += 1
            left = 24 - width
    return breaks


def _feasible(jobs):
    finish = 0
    for release, duration, deadline in jobs:
        if release > finish:
            finish = release
        finish += duration
        if finish > deadline:
            return False
    return True


def _rough(samples):
    return sum(map(abs, map(sub, samples, samples[1:]))) >= 80 * (len(samples) - 1)


def _refresh(score, rows, n, target):
    """A complete binary refresh. Probe the compulsory prefix before choosing a side."""
    stream = iter(rows)
    prefix = min(target, n - target + 1)
    hits = sum(map(score, islice(stream, prefix)))
    needed = target - hits
    if not needed:
        return True
    remaining = n - prefix
    if needed > remaining:
        return False
    if 2 * needed <= remaining + 1:
        good = filter(score, stream)
        return next(islice(good, needed - 1, None), None) is not None
    bad = filterfalse(score, stream)
    return next(islice(bad, remaining - needed, None), None) is None


def improved(payload):
    kind, initial, frames = payload
    if kind == "page":
        return _decide(initial, frames, _breaks, 1, 7)
    if kind == "dispatch":
        return _decide(initial, frames, _feasible, 0, 1)
    if kind == "sensor":
        return _decide(initial, frames, _rough, 0, 1)
    raise ValueError(kind)


def _decide(initial, frames, score, minimum, span):
    """The score callback returns an integer excess in [0, span]."""
    n = len(initial)
    floor = minimum * n
    ceiling = floor + span * n
    low, high = floor, ceiling
    # Before replay these bounds refer to the state just before the deferred batches.
    deferred = []
    radius = 0
    dirty = {}
    saved = {}
    cursor = 0
    answers = []
    for edits, target in frames:
        radius += span * len(edits)
        if (target <= floor or target > ceiling
                or target <= low - radius or target > high + radius):
            if edits:
                deferred.append(edits)
            answers.append(target <= low)
            continue

        # Replay only when the coarse interval straddles the threshold.
        # A complete final batch can make the whole deferred history irrelevant.
        before = len(dirty)
        if deferred:
            if len(edits) >= n:
                edits = dict(edits)
            if len(edits) < n:
                for batch in deferred:
                    dirty.update(batch)
            deferred.clear()
        dirty.update(edits)
        radius = 0
        count = len(dirty)
        if count == n:
            low, high = floor, ceiling
            cursor = n
            if span == 1 and len(edits) >= n:
                answers.append(_refresh(score, dirty.values(), n, target - floor))
                continue
        elif count > before and cursor:
            # Existing keys keep their insertion positions even on repeated writes.
            fresh = islice(reversed(dirty), count - before)
            if cursor == n:
                low -= sum(map(saved.__getitem__, fresh))
                high = low + span * count
            else:
                for i in fresh:
                    if i < cursor:
                        old = saved[i]
                        low -= old
                        high += span - old

        if low < target <= high and cursor < n:
            # For a clean prefix, group score calls. Bound speculation by
            # a constant times the minimum number of necessary probes.
            if not dirty:
                gap = min(target - low, high - target + 1)
                stop = min(n, cursor + 4 * ((gap + span - 1) // span))
                values = list(map(score, initial[cursor:stop]))
                saved.update(enumerate(values, cursor))
                low += sum(values)
                high = low + (n - stop) * span
                cursor = stop

            while low < target <= high and cursor < n:
                if cursor not in dirty:
                    value = score(initial[cursor])
                    saved[cursor] = value
                    low += value
                    high -= span - value
                cursor += 1

        if low < target <= high:
            # All unresolved slots are now in dirty. Near a boundary try
            # individual witnesses. Otherwise commit the remaining batch.
            if 4 * min(target - low, high - target + 1) < high - low:
                while low < target <= high:
                    i, row = dirty.popitem()
                    value = score(row)
                    saved[i] = value
                    low += value
                    high -= span - value
            else:
                values = list(map(score, dirty.values()))
                low += sum(values)
                high = low
                saved.update(zip(dirty, values))
                dirty.clear()
        answers.append(low >= target)
    return tuple(answers)
