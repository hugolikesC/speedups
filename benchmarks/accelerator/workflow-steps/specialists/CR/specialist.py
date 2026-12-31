"""Exact frame and budget totals for the contiguous display archive."""

from itertools import accumulate


def _clip(nxt, cost, start):
    # A backward edge or a still ends each contiguous playback interval.
    # There is at most one forward skip, across the alternate title.
    first = 0
    cut = gap = 0
    for i in range(start - 1, -1, -1):
        dest = nxt[i]
        if dest != i + 1:
            if dest <= i:
                first = i + 1
                break
            cut = i + 1
            gap = dest - cut

    for i in range(start, len(nxt)):
        dest = nxt[i]
        if dest != i + 1:
            if dest <= i:
                stop = i + 1
                loop = dest
                break
            cut = i + 1
            gap = dest - cut

    prefix = list(accumulate(cost[first:stop], initial=0))
    omitted = prefix[cut + gap - first] - prefix[cut - first] if gap else 0
    lap = prefix[-1] - prefix[loop - first]
    return first, stop, cut, gap, omitted, loop, stop - loop, lap, prefix


def solve(nxt, cost, queries):
    """Return the cursor and total signed excess for each preview."""
    if not queries:
        return ()

    # Bound the total cost of literal previews by n + 4 * len(queries).
    short = min(128, 4 + len(nxt) // len(queries))
    active = directory = None
    first = stop = 0
    answers = []
    append = answers.append

    for start, steps in queries:
        if not steps:
            append((start, 0))
            continue
        if steps == 1:
            append((nxt[start], cost[start]))
            continue
        if nxt[start] == start:
            append((start, steps * cost[start]))
            continue

        if not first <= start < stop:
            if steps <= short:
                frame = start
                total = 0
                for _ in range(steps):
                    total += cost[frame]
                    frame = nxt[frame]
                append((frame, total))
                continue
            # A batch confined to one clip needs no archive-wide directory.
            if directory is None and active is not None:
                directory = [None] * len(nxt)
                directory[first:stop] = [active] * (stop - first)
            active = None if directory is None else directory[start]
            if active is None:
                active = _clip(nxt, cost, start)
                if directory is not None:
                    lo, hi = active[:2]
                    directory[lo:hi] = [active] * (hi - lo)
            first, stop, cut, gap, omitted, loop, period, lap, prefix = active

        # Advance in physical order, crossing the skipped title at most
        # once. The repeating suffix contains no such jump.
        end = start + steps
        total = -prefix[start - first]
        if start < cut <= end:
            end += gap
            total -= omitted
        if end >= stop:
            turns, phase = divmod(end - loop, period)
            end = loop + phase
            total += turns * lap
        append((end, total + prefix[end - first]))
    return tuple(answers)
