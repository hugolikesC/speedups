"""Ordered output and position sums for evenly distributed integer actions."""

from math import gcd
from random import Random


def _ticks(length, base, step, phase, low, high):
    """Visit every position with an integer accumulator."""
    moment = 0
    if len(low) == len(high) == 1:
        data = bytearray(low) * length
        mark = high[0]
        for i in range(length):
            phase += step
            if phase >= base:
                phase -= base
                data[i] = mark
                moment += i
    else:
        data = bytearray()
        for i in range(length):
            phase += step
            if phase >= base:
                phase -= base
                data.extend(high)
                moment += i
            else:
                data.extend(low)
    return bytes(data), moment


def _events(length, base, step, phase, low, high):
    """Mark only minority events in at most one reduced period."""
    if length < 12:
        return _ticks(length, base, step, phase, low, high)
    flip = 2*step > base
    if flip:
        step, phase = base - step, base - 1 - phase
        low, high = high, low
    if not step:
        return low * length, length*(length-1)//2 if flip else 0
    g = gcd(base, step)
    period = base // g
    width = min(length, period)
    copies, tail = divmod(length, width)

    single = len(low) == len(high) == 1
    if single:
        data = bytearray(low) * width
        mark = high[0]
    else:
        # The longest applicable integer encoding has 37 bytes.
        data = bytearray(width)
        mark = 1
        while mark in low:
            mark += 1

    events = range(base - phase - 1, width*step, base)
    if width == period:
        for numerator in events:
            data[numerator // step] = mark
        # Sum over a complete period by summing its permuted residues.
        total = (period - 1)*(len(events) + 1)//2 - phase//g
    else:
        total = 0
        for numerator in events:
            i = numerator // step
            data[i] = mark
            total += i

    tile = bytes(data)
    if not single:
        tile = tile.replace(b"\0", low).replace(bytes((mark,)), high)
    moment = copies*total + width*len(events)*(copies*(copies-1)//2)
    data = tile * copies
    if tail:
        extra = (phase + tail*step)//base
        moment += copies*width*extra + sum(v//step for v in events[:extra])
        data += tile[:(tail-extra)*len(low) + extra*len(high)]
    if flip:
        moment = length*(length-1)//2 - moment
    return data, moment


def _fold(length, base, step, phase, low, high):
    """Replace gaps between carries by a smaller accumulator problem."""
    if length < 12:
        return _ticks(length, base, step, phase, low, high)
    hits = (phase + length*step)//base
    if hits == 0:
        return low * length, 0
    if hits == length:
        return high * length, length*(length-1)//2

    left, right = [], []
    moment, sign = 0, 1
    while True:
        first, intercept = divmod(base - phase - 1, step)
        last = (hits*base - phase - 1)//step
        left.append(low*first + high)
        if last + 1 < length:
            right.append(low*(length-1-last))
        if hits == 1:
            moment += sign*first
            break

        gap, remainder = divmod(base, step)
        longer = last - first - gap*(hits-1)
        # Each long gap shifts all later events by one. The recursive
        # position sum enters with the opposite sign.
        moment += sign*(hits*first + gap*(hits*(hits-1)//2) + (hits-1)*longer)
        short = low*(gap-1) + high
        if not longer:
            left.append(short*(hits-1))
            break
        low, high = short, low + short
        length, hits = hits - 1, longer
        base, step, phase = step, remainder, intercept
        sign = -sign

    left.extend(reversed(right))
    return b"".join(left), moment


def _outline(points, build):
    """Plot each edge in eight directions and close the signed area."""
    x, y = points[0]
    area = 0
    chunks = []
    for u, v in points[1:]:
        dx, dy = u - x, v - y
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        a, b = abs(dx), abs(dy)
        if a == b == 0:
            continue
        if a >= b:
            n, m, axis, orientation = a, b, sx, sx*sy
        else:
            n, m, axis, orientation = b, a, 3*sy, -sx*sy
        steps, moment = build(n, n, m, n//2, bytes((4+axis,)), bytes((4+sx+3*sy,)))
        chunks.append(steps)
        area += x*v - y*u + orientation*(2*moment - (n-1)*m)
        x, y = u, v
    return b"".join(chunks), area + x*points[0][1] - y*points[0][0]


def _unsigned(number):
    value = bytearray()
    while number >= 128:
        value.append(128 | (number & 127))
        number >>= 7
    value.append(number)
    return bytes(value)


def _groups(files, build):
    """Encode balanced row group lengths and sum their end offsets."""
    results = []
    for rows, groups in files:
        size, extra = divmod(rows, groups)
        index, moment = build(groups, groups, extra, 0, _unsigned(size), _unsigned(size+1))
        ends = size*(groups*(groups+1)//2) + groups*extra - moment
        results.append((index, ends))
    return tuple(results)


def _frames(job, build):
    """Make a selection mask with rotating destination IDs and a final cursor."""
    length, base, rate, phase, lanes, lane, first = job
    mask, moment = build(length, base, rate, phase, b"\0", b"\1")
    if lanes > 1:
        tagged = bytearray(mask)
        for i in range(min(lanes, length)):
            destination = (lane+i) % lanes + 1
            if destination != 1:
                tagged[i::lanes] = tagged[i::lanes].replace(b"\1", bytes((destination,)))
        mask = bytes(tagged)
    kept, end = divmod(phase + rate*length, base)
    return mask, (first+length, end, (lane+length) % lanes), kept, first*kept + moment


def _run(payload, build):
    operation, data = payload
    if operation == "outline":
        return _outline(data, build)
    if operation == "index":
        return _groups(data, build)
    if operation == "frames":
        return _frames(data, build)
    raise ValueError("unknown operation")


def direct(payload):
    return _run(payload, _ticks)


def strong(payload):
    return _run(payload, _events)


def optimized(payload):
    return _run(payload, _fold)


def cases(seed):
    rng = Random(seed)

    def pick(start, stop):
        return start + int((stop-start)*rng.random())

    a = (pick(-50, 51), pick(-50, 51))
    outline = (a, (pick(930, 1160), pick(300, 515)),
               (pick(555, 750), pick(960, 1210)), (pick(-350, -140), pick(390, 650)), a)
    files = []
    for size in (127, pick(600, 1200), 16383):
        groups = pick(940, 1280)
        files.append((size*groups + pick(groups//3, 2*groups//3), groups))

    base = pick(29600, 30401)
    frames = (pick(3200, 3901), base, pick(10200, 13900), pick(0, base),
              3, pick(0, 3), pick(8000, 16000))

    strokes = [(0, 0)]
    for _ in range(220):
        x, y = strokes[-1]
        span = 7 if pick(0, 4) else 21
        strokes.append((x + pick(-span, span+1), y + pick(-span, span+1)))

    return {"first": ("outline", outline), "second": ("index", tuple(files)),
            "third": ("frames", frames), "adverse": ("outline", tuple(strokes))}


def label():
    return ("Trace a raster outline and compute twice its signed area",
            "Encode balanced row group lengths for several data files",
            "Route selected camera frames to rotating output channels",
            "Draw many short strokes with frequent changes of direction")
