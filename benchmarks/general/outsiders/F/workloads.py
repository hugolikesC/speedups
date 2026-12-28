"""First sampled crossing of a vertical guide on a relative camera track."""

from bisect import bisect_left
from itertools import accumulate
from random import Random


def label():
    return (
        "Check a camera guide before and after moving one keyframe",
        "Check a camera guide while shifting long groups of shots",
    )


def _step(points, i):
    delta = points[i] - (points[i - 1] if i else 0)
    return 100 * i, max(delta, 0), max(-delta, 0)


def _edit_track(points, selections, together):
    x = list(points)
    events = []
    for start, anchor, stop in selections:
        if not together:
            start, stop = anchor, anchor + 1

        # Align the selected keyframe to a 16-pixel guide. Keep the camera
        # on the canvas and choose the next guide if already aligned.
        guide = max(16, ((x[anchor] + 8) // 16) * 16)
        if guide == x[anchor] or min(x[start:stop]) + guide - x[anchor] < 0:
            guide += 16
        shift = guide - x[anchor]
        events.append(guide)
        for i in range(start, stop):
            x[i] += shift

        # The selection keeps its internal offsets. Only its two boundaries
        # change. Write the positive correction first, then query again.
        indices = (start, stop) if shift > 0 else (stop, start)
        for i in indices:
            events.append((i, _step(x, i)))
        events.append(guide)
    return tuple(events)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return rng.getrandbits(32) % n

    # Eight pans along a wide illustration. The camera pauses, then moves
    # back a little to reframe each detail. The final point is fixed.
    points = [0]
    cuts = [1]
    for _ in range(8):
        speed = 4 + pick(5)
        for _ in range(26 + pick(15)):
            points.append(points[-1] + speed)
        points.extend([points[-1]] * (4 + pick(7)))
        retreat = 2 + pick(4)
        for _ in range(5 + pick(7)):
            points.append(points[-1] - retreat)
        cuts.append(len(points))
    points.append(points[-1])
    rows = tuple(_step(points, i) for i in range(len(points)))

    selections = []
    for _ in range(20):
        shots = 3 + pick(4)
        first = pick(9 - shots)
        start, stop = cuts[first], cuts[first + shots]
        anchor = start + pick(stop - start)
        selections.append((start, anchor, stop))

    return {
        "ordinary": ("stock", rows, _edit_track(points, selections, False)),
        "adverse": ("stock", rows, _edit_track(points, selections, True)),
    }


def special(payload):
    """Search prefix maxima and reconnect to an unchanged suffix when possible."""
    kind, initial, events = payload
    if kind != "stock":
        raise ValueError(kind)
    rows = list(initial)
    n = len(rows)
    positions = list(accumulate(right - left for _, right, left in rows))
    peaks = list(accumulate(positions, max))
    first, last = n, -1
    replies = []

    for event in events:
        if type(event) is tuple:
            i, new = event
            old = rows[i]
            rows[i] = new
            if new[1] - new[2] != old[1] - old[2]:
                first = min(first, i)
                last = max(last, i)
            continue

        # The prefix before first is valid. Above last, each saved state
        # follows from its saved predecessor and the current movement.
        if first and peaks[first - 1] >= event:
            hit = bisect_left(peaks, event, 0, first)
        else:
            x = positions[first - 1] if first else 0
            top = peaks[first - 1] if first else None
            for i in range(first, n):
                _, right, left = rows[i]
                x += right - left
                if top is None or x > top:
                    top = x
                if i >= last and x == positions[i] and top == peaks[i]:
                    # The remaining suffix now follows from a correct state.
                    first, last = n, -1
                    hit = bisect_left(peaks, event, i)
                    break
                positions[i], peaks[i] = x, top
                if x >= event:
                    hit = i
                    first = i + 1
                    # The next saved state may still depend on the old point.
                    last = max(last, first) if first < n else -1
                    break
            else:
                first, last, hit = n, -1, n
        replies.append(None if hit == n else (hit, rows[hit][0], positions[hit]))
    return tuple(replies)
