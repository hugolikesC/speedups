"""Thresholds by coalescing all unresolved writes between exact snapshots."""

from itertools import filterfalse, islice
from operator import sub


def _wraps(widths):
    # Each nonempty paragraph already contributes one line.
    remaining = 25
    extra = 0
    for width in widths:
        remaining -= width + 1
        if remaining < 0:
            extra += 1
            remaining = 24 - width
    return extra


def _meets_deadlines(schedule):
    end = 0
    for release, work, deadline in schedule:
        end = (release if end < release else end) + work
        if end > deadline:
            return False
    return True


def _rough(trace):
    return sum(map(abs, map(sub, trace, trace[1:]))) >= 80 * (len(trace) - 1)


def competitor(payload):
    """Return the complete ordered Boolean decisions for one independent job."""
    operation, initial, frames = payload
    n = len(initial)
    if operation == "page":
        score, base, span = _wraps, n, 7
    elif operation == "dispatch":
        score, base, span = _meets_deadlines, 0, 1
    elif operation == "sensor":
        score, base, span = _rough, 0, 1
    else:
        raise ValueError(operation)

    pending = dict(enumerate(initial))
    saved = {}
    low = base
    answers = []
    for edits, target in frames:
        before = len(pending)
        pending.update(edits)
        count = len(pending)
        if count == n:
            low = base
        elif count != before:
            # Replacements never move existing keys. Only appended keys were
            # part of the previous exact subtotal, even with repeated edits.
            if count == before + 1:
                low -= saved[next(reversed(pending))]
            else:
                added = islice(reversed(pending), count - before)
                low -= sum(map(saved.__getitem__, added))

        if low < target <= low + count * span:
            if span == 1 and count == n and len(edits) >= n:
                # All rows are available. Seek either the target-th success
                # or the (n-target+1)-th failure without building a snapshot.
                if 2 * target <= n:
                    hits = filter(score, pending.values())
                    answers.append(next(islice(hits, target - 1, None), None) is not None)
                else:
                    misses = filterfalse(score, pending.values())
                    answers.append(next(islice(misses, n - target, None), None) is None)
                continue

            # Commit the distinct outstanding versions together. Slots and
            # values iterate in the same order without sorting by index.
            values = list(map(score, pending.values()))
            low += sum(values)
            saved.update(zip(pending, values))
            pending.clear()
        answers.append(low >= target)
    return tuple(answers)
