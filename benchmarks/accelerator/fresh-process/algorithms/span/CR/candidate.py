"""Batch extrema and sums by sweeping only requested boundaries."""

from bisect import bisect_left


def _scan(values, left, right):
    size = right - left
    if not size:
        return None, None, 0
    if size == 1:
        x = values[left]
        return x, x, x
    if size == 2:
        x, y = values[left], values[left + 1]
        return (x, y, x + y) if x <= y else (y, x, x + y)
    part = values[left:right]
    return min(part), max(part), sum(part)


def _sweep(values, starts, ends, answers):
    low_at, lows = [], []
    high_at, highs = [], []
    active = total = previous = 0
    opened = False

    for edge in sorted(starts.keys() | ends.keys()):
        if active == 1 and opened and edge in ends:
            # The only live request just opened and is already complete.
            answers[ends[edge][0]] = _scan(values, previous, edge)
            active = 0
        elif active:
            low, high, subtotal = _scan(values, previous, edge)
            total += subtotal

            # At an end-only boundary, no future range can separate this
            # piece from its predecessor. Keep only improvements there.
            if opened or low < lows[-1]:
                while lows and low <= lows[-1]:
                    lows.pop()
                    low_at.pop()
                lows.append(low)
                low_at.append(previous)
            if opened or high > highs[-1]:
                while highs and high >= highs[-1]:
                    highs.pop()
                    high_at.pop()
                highs.append(high)
                high_at.append(previous)

            closing = ends.get(edge, ())
            for request in closing:
                left = request[0]
                answers[request] = (
                    lows[bisect_left(low_at, left)],
                    highs[bisect_left(high_at, left)],
                    total - starts[left],
                )
            active -= len(closing)

        opened = edge in starts
        if opened:
            if not active and lows:
                low_at.clear()
                lows.clear()
                high_at.clear()
                highs.clear()
                total = 0
            # Once a start is reached, its count gives way to its prefix sum.
            active += starts[edge]
            starts[edge] = total
        previous = edge


def solve(values, requests):
    if not requests:
        return ()
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        return (_scan(values, *requests[0]),) * len(requests)

    answers = dict.fromkeys(requests)
    # Budget at most eight input lengths for short scans beyond pairs.
    cutoff = max(2, min(32, 8 * len(values) // len(answers)))
    starts, ends = {}, {}
    for request in answers:
        left, right = request
        if right - left <= cutoff:
            answers[request] = _scan(values, left, right)
        else:
            starts[left] = starts.get(left, 0) + 1
            ends.setdefault(right, []).append(request)
    if starts:
        _sweep(values, starts, ends, answers)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))
