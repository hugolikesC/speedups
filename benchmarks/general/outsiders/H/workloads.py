"""Replay a recorded cleaning route over packed floor simulation maps."""

from operator import itemgetter
from random import Random


def label():
    return ("Back-and-forth cleaning route across simulated floor cost maps",
            "Cleaning route with short turns, pauses and repeated visits")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random()*n)

    width, height = 96, 40
    # Each scenario starts with the same floor tiles and adds patches of
    # different traversal cost. The route recorder knows nothing about them.
    floor = bytes(12 + 8*((x//8 + y//8) % 4) + draw(8)
                  for y in range(height) for x in range(width))
    scenarios = []
    for _ in range(24):
        plane = bytearray(floor)
        for _ in range(12):
            w, h = 3 + draw(14), 2 + draw(8)
            x, y = draw(width-w+1), draw(height-h+1)
            stripe = bytes((48 + draw(208),))*w
            for j in range(y, y+h):
                start = j*width+x
                plane[start:start+w] = stripe
        scenarios.append(bytes(plane))
    fields = tuple(scenarios)

    across, down = 64 + draw(33), 16 + draw(9)
    left, top = draw(width-across+1), draw(height-down+1)
    sweep = []
    for row in range(down):
        base = (top+row)*width + left
        line = range(base, base+across)
        sweep.extend(reversed(line) if row % 2 else line)

    # Replay an equally long log from a controller that makes corrections.
    moves = ((1, 0), (0, 1), (-1, 0), (0, -1))
    route = []
    x = y = heading = 0
    for _ in range(across*down):
        route.append((top+y)*width + left+x)
        if draw(12) == 0:
            continue
        steering = draw(5)
        heading = (heading + (steering == 0) - (steering == 1)) % 4
        dx, dy = moves[heading]
        if not (0 <= x+dx < across and 0 <= y+dy < down):
            heading = (heading+2) % 4
            dx, dy = moves[heading]
        x, y = x+dx, y+dy

    return {"ordinary": ("picklist", tuple(sweep), fields),
            "adverse": ("picklist", tuple(route), fields)}


def _slices(order):
    """Return disjoint runs in request order or decline the plan."""
    chunks = []
    n = len(order)
    i = 0
    while i < n:
        if n-i < 8:
            return None
        start = order[i]
        stride = order[i+1]-start
        if not stride:
            return None
        end = i+2
        while end < n and order[end]-order[end-1] == stride:
            end += 1
        if end-i < 8:
            return None
        last = order[end-1]
        # Python interprets a negative stop from the end of the buffer.
        stop = last+1 if stride > 0 else (last-1 if last else None)
        chunks.append(slice(start, stop, stride))
        i = end
    return chunks


def special(payload):
    """Extract every position, retaining duplicate visits and scenario order."""
    op, order, fields = payload
    if op != "picklist":
        raise ValueError(op)
    if not order or not fields:
        return (b"",)*len(fields)
    if len(order) == 1:
        i = order[0]
        return tuple(field[i:i+1] for field in fields)

    chunks = _slices(order)
    if chunks is None:
        take = itemgetter(*order)
        return tuple(map(bytes, map(take, fields)))
    spans = itemgetter(*chunks)
    parts = map(spans, fields)
    if len(chunks) == 1:
        return tuple(parts)
    return tuple(map(b"".join, parts))
