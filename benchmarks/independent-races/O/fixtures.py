"""Shortest four-neighbour routes through packed occupancy rasters."""

from functools import partial
from random import Random

_PAD = 8
_WAVE_PAIRS = 4
_ROW_BLOCK = 64


def _read(raw, stride):
    """Decode at most 64 packed rows per block."""
    rows = []
    for base in range(0, len(raw), _ROW_BLOCK * stride):
        stop = min(base + _ROW_BLOCK * stride, len(raw))
        rows.extend(int.from_bytes(raw[i:i+stride], "little")
                    for i in range(base, stop, stride))
        yield None
    return rows


def _cover(required, rows):
    """Number of rows needed to cover all required column bits."""
    for i, row in enumerate(rows):
        if not required:
            return i
        required &= ~row
    return len(rows)


def _windows(rows, width, source, goal):
    """Candidate row intervals and largest distance each can certify."""
    sy, sx = divmod(source, width)
    ty, tx = divmod(goal, width)
    x, u = sorted((sx, tx))
    y, v = sorted((sy, ty))
    span = ((1 << (u - x + 1)) - 1) << x
    missing = span
    west = east = north = south = 0
    # Each intervening row must be crossed. Some force a side excursion.
    for row in rows[y:v+1]:
        missing &= ~row
        if not row:
            return ()
        if not (row & span):
            left, right = row & ((1 << x) - 1), row >> (u + 1)
            if not right:
                west = max(west, x + 1 - left.bit_length())
            if not left:
                east = max(east, (right & -right).bit_length())
    # Check the same condition on columns without transposing the map.
    if missing:
        above, below = rows[:y][::-1], rows[v+1:]
        upper = lower = 0
        for row in above:
            upper |= row
        for row in below:
            lower |= row
        if missing & ~(upper | lower):
            return ()
        north = _cover(missing & ~lower, above)
        south = _cover(missing & ~upper, below)

    height = len(rows)
    full = (0, height, width * height - 1)
    first = max(0, y - north - _PAD)
    stop = min(height, v + south + _PAD + 1)
    if first == 0 and stop == height:
        return (full,)
    # Leaving the strip costs at least _PAD + 1 extra moves out and
    # the same number back, beyond the compulsory excursions.
    limit = u - x + v - y + 2 * (west + east + north + south + _PAD + 1)
    return ((first, stop, limit), full)


def _start(raw, width, source, goal, first, stop):
    """Start on the only distance parity that can contain the goal."""
    stride = width // 8
    free = int.from_bytes(raw[first*stride:stop*stride], "little")
    wave = (1 << (source - first*width)) & free
    ty, tx = divmod(goal, width)
    sy, sx = divmod(source, width)
    lower = abs(sx - tx) + abs(sy - ty)
    if lower & 1:
        q = wave | (wave << (width + 1))
        wave = ((q >> 1) | (q >> width)) & free
    return free, wave, 1 << (goal - first*width), lower


def _pair(wave, free, width):
    # One move has offsets -1, +width, -width, +1. Factor the shifts.
    q = wave | (wave << (width + 1))
    wave = ((q >> 1) | (q >> width)) & free
    q = wave | (wave << (width + 1))
    return ((q >> 1) | (q >> width)) & free


def _direct(raw, width, source, goal):
    """Bit-parallel breadth-first search without suspension."""
    stride = width // 8
    rows = [int.from_bytes(raw[i:i+stride], "little")
            for i in range(0, len(raw), stride)]
    for first, stop, limit in _windows(rows, width, source, goal):
        free, wave, target, lower = _start(raw, width, source, goal, first, stop)
        distance = lower & 1
        while wave and distance <= limit:
            if distance >= lower and wave & target:
                return distance
            ahead = _pair(wave, free, width)
            if ahead == wave:
                break
            wave = ahead
            distance += 2
    return -1


def _wave(raw, width, source, goal):
    rows = yield from _read(raw, width // 8)
    windows = _windows(rows, width, source, goal)
    yield None
    budget = _WAVE_PAIRS
    for first, stop, limit in windows:
        free, wave, target, lower = _start(raw, width, source, goal, first, stop)
        distance = lower & 1
        while wave and distance <= limit:
            if distance >= lower and wave & target:
                return distance
            ahead = _pair(wave, free, width)
            wave = 0 if ahead == wave else ahead
            distance += 2
            budget -= 1
            if not budget:
                yield None
                budget = _WAVE_PAIRS
    return -1


def _rows(raw, width, source, goal):
    """Flood east and south for each budget of west and north steps."""
    rows = yield from _read(raw, width // 8)
    windows = _windows(rows, width, source, goal)
    yield None
    sy, sx = divmod(source, width)
    ty, tx = divmod(goal, width)
    target = 1 << tx
    budget = _ROW_BLOCK
    for start, stop, limit in windows:
        free = rows[start:stop]
        height = len(free)
        frontier = [0] * (height + 1)
        distance = tx - sx + ty - sy
        top = bottom = sy - start
        goal_row = ty - start
        south = 1 << sx
        while distance <= limit:
            first, last = height, -1
            for y in range(top, height):
                # The frontier is overwritten from top to bottom. Rows y
                # and y+1 are old. South is already on the current pass.
                line = free[y]
                seeds = (south | (frontier[y] >> 1) | frontier[y+1]) & line
                if seeds:
                    # Carry from the first seed fills its run to the east.
                    south = seeds | (line & ~(line + seeds))
                    free[y] ^= south
                    if y == goal_row and south & target:
                        return distance
                    if first == height:
                        first = y
                    last = y
                else:
                    south = 0
                frontier[y] = south
                budget -= 1
                if not budget:
                    yield None
                    budget = _ROW_BLOCK
                if y >= bottom and not south:
                    break
            if last < 0:
                break
            top, bottom = max(0, first - 1), last
            south = 0
            distance += 2
    return -1


def _field(rng, layout):
    """Build a bit-packed map with fixed barriers and scattered obstacles."""
    width, height = 224, 160
    interior = (1 << (width - 1)) - 2
    bits = rng.getrandbits
    rows = [interior & ~(bits(width) & bits(width) & bits(width))
            for _ in range(height)]
    rows[0] = rows[-1] = 0

    def wall(x, y, w, h):
        keep = ~(((1 << w) - 1) << x)
        for j in range(y, y + h):
            rows[j] &= keep

    if layout == "chicane":
        start, end = (22, 16), (202, 144)
        # Alternating openings force a short westward correction.
        wall(114, 52, 109, 3)
        wall(1, 64, 113, 3)
        wall(113, 76, 110, 3)
    elif layout == "spur":
        start, end = (97, 32), (127, 40)
        wall(112, 1, 6, 96)
    else:
        start, end = (74, 40), (149, 120)
        wall(40, 80, 183, 6)

    # Leave clear staging space at both endpoints.
    for x, y in (start, end):
        for j in range(y - 2, y + 3):
            rows[j] |= 31 << (x - 2)
    raw = b"".join(line.to_bytes(width // 8, "little") for line in rows)
    return raw, width, start[1]*width + start[0], end[1]*width + end[0]


def cases(seed):
    """Yield independent route requests and fresh search factories."""
    rng = Random(seed)
    for layout in ("chicane", "spur", "bank"):
        request = _field(rng, layout)
        yield "o-" + layout, partial(_direct, *request), {
            "wave": partial(_wave, *request),
            "rows": partial(_rows, *request),
        }
