"""Count strictly ordered cross-stream pairs in two chronological logs."""
from bisect import bisect_left, bisect_right
from random import Random


def _trim(left, right):
    """Exclude right values with rank zero or full rank, crediting the latter."""
    if not left:
        return 0, 0, 0
    start = bisect_right(right, left[0])
    stop = bisect_right(right, left[-1], start)
    return start, stop, (len(right) - stop) * len(left)


def _direct(left, right):
    """Use exact rank runs to decide when to switch to a linear scan."""
    pos, stop, total = _trim(left, right)
    rank = 1
    while pos < stop:
        before = pos + rank
        for _ in range(4):
            rank = bisect_left(left, right[pos], rank)
            end = bisect_right(right, left[rank], pos + 1, stop)
            total += (end - pos) * rank
            pos = end
            if pos == stop:
                return total
            rank += 1
        # Short runs make repeated binary searches expensive. Scan the
        # next slice, keeping all of the work already done on this prefix.
        if pos + rank - before < 64:
            end = min(stop, pos + 512)
            edge = left[rank]
            for value in right[pos:end]:
                while edge < value:
                    rank += 1
                    edge = left[rank]
                total += rank
            pos = end
    return total


def _sweep(left, right):
    """Bound both linear scans per block, even across long gaps."""
    pos, stop, total = _trim(left, right)
    rank = 1
    while pos < stop:
        rank = bisect_left(left, right[pos], rank)
        limit = left[min(rank + 256, len(left) - 1)]
        end = bisect_right(right, limit, pos + 1, min(stop, pos + 192))
        edge = left[rank]
        for value in right[pos:end]:
            while edge < value:
                rank += 1
                edge = left[rank]
            total += rank
        pos = end
        if pos < stop:
            yield None
    return total


def _runs(left, right):
    """A separate search for each distinct strict rank in the right stream."""
    pos, stop, total = _trim(left, right)
    rank = 1
    while pos < stop:
        for _ in range(24):
            rank = bisect_left(left, right[pos], rank)
            end = bisect_right(right, left[rank], pos + 1, stop)
            total += (end - pos) * rank
            pos = end
            if pos == stop:
                return total
            rank += 1
        yield None
    return total


def _case(name, left, right):
    # Bind only the input streams. Every call computes its own bounds and ranks.
    return name, lambda: _direct(left, right), {
        "sweep": lambda: _sweep(left, right),
        "runs": lambda: _runs(left, right),
    }


def _streams(seed, label, initial, final):
    """Generate two logs directly in order, using irregular positive gaps."""
    draw = Random(f"{label}-{seed}").random
    queues = ([], [])
    side = int(2 * draw())
    elapsed = streak = 0
    for i in range(16384):
        elapsed += 1 + int(1000 * draw())
        queues[side].append(elapsed)
        streak += 1
        if draw() < (initial if i < 12288 else final) or streak == 256:
            side ^= 1
            streak = 0
    return tuple(queues[0]), tuple(queues[1])


def _inputs(seed):
    for label, first, last in (("round-robin", 0.90, 0.90),
                               ("batched", 0.01, 0.01),
                               ("draining", 0.015, 0.50)):
        left, right = _streams(seed, label, first, last)
        yield "p-" + label, left, right


def cases(seed):
    """Yield three independent requests with the same two procedures."""
    for name, left, right in _inputs(seed):
        yield _case(name, left, right)
