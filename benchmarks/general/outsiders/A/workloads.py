"""Find the best total priority of nonoverlapping labels at every chart width."""

from bisect import bisect_left, insort
from random import Random


def label():
    return (
        "Editing individual timeline captions and their display priorities",
        "Previewing type sizes across a whole timeline",
    )


def _option(right, pixels, priority, scale=100):
    # Round outwards to the next eight-pixel column, including label padding.
    width = (pixels * scale + 799) // 800
    return right, right - width, priority


def cases(seed):
    draw = Random(seed).random

    def pick(lo, hi):
        return lo + int(draw() * (hi - lo + 1))

    columns = 120
    rows = []
    labels = []
    # Leave space before the first event even at the largest preview scale.
    anchor = pick(14, 18)
    for end in range(1, columns + 1):
        rows.append((end, end - 1, 0))  # Leave this column empty.
        if end == anchor:
            short, full = pick(14, 30), pick(38, 80)
            importance, bonus = pick(2, 12), pick(1, 6)
            labels.append((len(rows), short, full, bonus))
            rows.append(_option(end, short, importance))
            rows.append(_option(end, full, importance + bonus))
            anchor += pick(2, 6)
    initial = tuple(rows)

    revisions = []
    for _ in range(12):
        i, _, _, bonus = labels[pick(0, len(labels) - 1)]
        end, left, _ = rows[i]
        _, full_left, full_score = rows[i + 1]
        if pick(0, 1):
            # A rewrite can change the measured width of the full caption.
            batch = ((i + 1, _option(end, pick(38, 80), full_score)),)
        else:
            # Both versions refer to the same event.
            priority = pick(2, 12)
            batch = ((i, (end, left, priority)),
                     (i + 1, (end, full_left, priority + bonus)))
        for slot, value in batch:
            rows[slot] = value
        revisions.append(batch)

    rows = list(initial)
    previews = []
    for scale in (110, 125, 135, 120, 100, 90, 80, 100):
        changed = []
        for i, short, full, _ in labels:
            for slot, pixels in ((i, short), (i + 1, full)):
                end, _, priority = rows[slot]
                candidate = _option(end, pixels, priority, scale)
                if candidate != rows[slot]:
                    rows[slot] = candidate
                    changed.append((slot, candidate))
        previews.append(tuple(changed))

    return {
        "ordinary": ("schedule", columns + 1, initial, tuple(revisions)),
        "adverse": ("schedule", columns + 1, initial, tuple(previews)),
    }


def _groups(count, rows):
    """Keep explicit groups except for columns that only copy their predecessor."""
    groups, copies = [], set()
    start = 0
    for end in range(1, count):
        stop = start
        while stop < len(rows) and rows[stop][0] == end:
            stop += 1
        if stop == start + 1 and rows[start] == (end, end - 1, 0):
            copies.add(start)
        else:
            # An empty group resets the value to zero in the general interface.
            groups.append((end, start, stop))
        start = stop
    return groups, copies


def _refresh(count, rows, groups, scores, first=0, last=0):
    """Start rebuilding only at the first affected score, then expand gaps in bulk."""
    rebuilding = not scores
    value = 0
    for k in range(bisect_left(groups, (first,)), len(groups)):
        end, lo, hi = groups[k]
        if rebuilding:
            scores.extend([value] * (end - len(scores)))
        elif end > last:
            # All edits have been accounted for without changing any score.
            return False
        value = 0
        for _, left, priority in rows[lo:hi]:
            candidate = scores[left] + priority
            if candidate > value:
                value = candidate
        if not rebuilding and value != scores[end]:
            del scores[end:]
            rebuilding = True
    if rebuilding:
        scores.extend([value] * (count - len(scores)))
    return rebuilding


def special(payload):
    """Process schedule batches online, including edits to previously empty columns."""
    _, count, initial, batches = payload
    rows = list(initial)
    groups, copies = _groups(count, rows)
    scores = []
    _refresh(count, rows, groups, scores)
    current = tuple(scores)
    replies = [current]
    for batch in batches:
        first, last = count, 0
        for slot, replacement in batch:
            if rows[slot] == replacement:
                continue
            rows[slot] = replacement
            end = replacement[0]
            if slot in copies:
                copies.remove(slot)
                insort(groups, (end, slot, slot + 1))
            if end < first:
                first = end
            if end > last:
                last = end
        if first < count and _refresh(count, rows, groups, scores, first, last):
            current = tuple(scores)
        replies.append(current)
    return tuple(replies)
