"""Elevation annotations for a road atlas, using ordered integer range summaries."""

from bisect import bisect_left, bisect_right
from random import Random


def label():
    return ("Draw two elevation charts at each kilometre mark of a scenic road",
            "Refresh short approach and exit insets at selected junctions")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Elevations in decimetres, one reading every 25 metres. Interpolate
    # successive grades, allowing small local variations in each rise.
    km = 24 + draw(7)
    level = 1800 + draw(1100)
    road = [level]
    rise = draw(21) - 10
    while len(road) <= 40 * km:
        steps = 12 + draw(29)
        target = draw(21) - 10
        for j in range(1, min(steps, 40 * km + 1 - len(road)) + 1):
            level += ((steps-j)*rise + j*target + steps//2) // steps + draw(3) - 1
            road.append(level)
        rise = target
    road = tuple(road)

    panels = []
    for center in range(0, len(road), 40):
        for radius in (120, 40):
            panels.append((max(0, center-radius), min(len(road), center+radius+1)))

    insets = []
    site = 14 + draw(41)
    while site + 12 < len(road):
        before, after = 8 + draw(5), 8 + draw(5)
        insets.append((site-before, site+2))
        insets.append((site-1, site+after+1))
        site += 50 + draw(45)

    return {"ordinary": ("pressure", road, tuple(panels)),
            "adverse": ("pressure", road, tuple(insets))}


def _turns(road):
    # Store the final sample of a level stretch when the slope reverses.
    positions, heights = [], []
    previous = road[0]
    rising = None
    for i, value in enumerate(road):
        if value == previous:
            continue
        up = value > previous
        if rising is not None and up != rising:
            positions.append(i-1)
            heights.append(previous)
        previous, rising = value, up
    return positions, heights


def _chart(first, rest):
    low = high = first
    loss = 0
    for height in rest:
        if height < low:
            low = height
        if height > high:
            high = height
        elif height < high - loss:
            loss = high - height
    return low, high, loss


def special(payload):
    """Report low, high and largest net descent, preserving the window order."""
    operation, road, windows = payload
    if operation != "pressure":
        raise ValueError(operation)
    if sum(end-start for start, end in windows) <= len(road):
        return tuple(None if a == b else _chart(road[a], road[a+1:b]) for a, b in windows)

    positions, heights = _turns(road)
    answers = []
    for start, end in windows:
        if start == end:
            answers.append(None)
        elif start+1 == end:
            answers.append((road[start], road[start], 0))
        else:
            lo = bisect_right(positions, start)
            hi = bisect_left(positions, end-1)
            rest = heights[lo:hi]
            rest.append(road[end-1])
            answers.append(_chart(road[start], rest))
    return tuple(answers)
