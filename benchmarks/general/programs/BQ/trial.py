"""Discover and fold repeated interiors in ordinary dense byte frames."""

from itertools import accumulate
from random import Random


def label():
    return (
        "Motor trajectory from cyclic acceleration commands with ramps",
        "Color usage in tiled image strips with borders",
        "Line lengths in batches of blank forms with headers and footers",
        "Color usage in tiles interrupted by an overprinted mark",
    )


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def framed(left, tile, right):
        size = 5100 + pick(1701)
        body = (tile * (1 + size // len(tile)))[:size]
        return left + body + right

    def command():
        ramp = bytes(128 + i // 5 for i in range(8 + pick(30)))
        cycle = bytes(121 + pick(15) for _ in range(26 + pick(45)))
        brake = bytes(127 - pick(4) for _ in range(5 + pick(42)))
        return framed(ramp, cycle, brake)

    def strip(marked):
        pixels = bytes(pick(16) for _ in range(30 + pick(71)))
        left = bytes((pick(16),)) * (5 + pick(32))
        right = bytes((pick(16),)) * (5 + pick(32))
        row = framed(left, pixels, right)
        if marked:
            i = len(row) * 7 // 8
            row = row[:i] + bytes((row[i] ^ 15,)) + row[i + 1:]
        return row

    def forms():
        title = ("Dispatch sheet %d\n" % (100 + pick(900))).encode("ascii")
        entry = (b"Item " + b"_" * (5 + pick(18)) + b"  Qty ____\n"
                 b"Bin " + b"_" * (3 + pick(8)) + b"  Checked [ ]\n")
        footer = b"Signed " + b"_" * (9 + pick(17))
        return title + entry * (90 + pick(40)) + footer

    return {
        "first": ("motion", tuple(command() for _ in range(5))),
        "second": ("palette", tuple(strip(False) for _ in range(5))),
        "third": ("lines", tuple(forms() for _ in range(5))),
        "adverse": ("palette", tuple(strip(True) for _ in range(5))),
    }


def direct(payload):
    """Single streaming pass, with one complete reply per frame."""
    kind, frames = payload
    answers = []
    if kind == "motion":
        velocity = position = 0
        for data in frames:
            for sample in data:
                velocity += sample - 128
                position += velocity
            answers.append((velocity, position))
    elif kind == "palette":
        for data in frames:
            bins = [0] * 16
            for pixel in data:
                bins[pixel] += 1
            answers.append(tuple(bins))
    else:
        breaks = column = longest = 0
        for data in frames:
            for char in data:
                if char == 10:
                    breaks += 1
                    if column > longest:
                        longest = column
                    column = 0
                else:
                    column += 1
            if column > longest:
                longest = column
            answers.append((breaks, column, longest))
    return tuple(answers)


# Built-in reducers for full frames and residual pieces.
def _motion(state, data):
    v, x = state
    n = len(data)
    return (v + sum(data) - 128 * n,
            x + n * v + sum(accumulate(data)) - 64 * n * (n + 1))


def _palette(state, data):
    return tuple(data.count(c) for c in range(16))


def _lines(state, data):
    breaks, column, longest = state
    parts = data.split(b"\n")
    if len(parts) == 1:
        column += len(data)
        return breaks, column, max(longest, column)
    longest = max(longest, column + len(parts[0]), max(map(len, parts)))
    return breaks + len(parts) - 1, len(parts[-1]), longest


def _motor_jump(state, left, unit, copies, right):
    v, x = _motion(state, left)
    dv, dx = _motion((0, 0), unit)
    x += copies * dx + len(unit) * (copies * v + dv * (copies * (copies - 1) // 2))
    return _motion((v + copies * dv, x), right)


def _color_jump(state, left, unit, copies, right):
    edges = left + right
    return tuple(edges.count(c) + copies * unit.count(c) for c in range(16))


def _line_jump(state, left, unit, copies, right):
    breaks, column, longest = _lines(state, left)
    parts = unit.split(b"\n")
    if len(parts) == 1:
        column += copies * len(unit)
        longest = max(longest, column)
    else:
        # The first boundary and each later seam may have different widths.
        last = len(parts[-1])
        longest = max(longest, max(column, last) + len(parts[0]), max(map(len, parts)))
        column = last
        breaks += copies * (len(parts) - 1)
    return _lines((breaks, column, longest), right)


def _program(kind):
    if kind == "motion":
        return (0, 0), _motion, _motor_jump
    if kind == "palette":
        return None, _palette, _color_jump
    return (0, 0, 0), _lines, _line_jump


def strong(payload):
    kind, frames = payload
    state, reduce_frame, _ = _program(kind)
    results = []
    for data in frames:
        state = reduce_frame(state, data)
        results.append(state)
    return tuple(results)


def _factor(data):
    """Offer one lag. Certify every skipped byte or fall back."""
    n = len(data)
    if n < 1024:
        return None
    # Leave both outer margins untouched. Look for at least four copies.
    limit = min(512, (n - 128) // 4)
    second = data.find(data[64:96], 65, 96 + limit)
    if second < 0:
        return None
    width = second - 64
    copies = (n - 128) // width
    stop = 64 + copies * width
    if not data.startswith(memoryview(data)[second:stop], 64):
        return None
    return data[:64], data[64:second], copies, data[stop:]


def optimized(payload):
    kind, frames = payload
    state, reduce_frame, jump = _program(kind)
    results = []
    for data in frames:
        plan = _factor(data)
        if plan is None:
            state = reduce_frame(state, data)
        else:
            state = jump(state, *plan)
        results.append(state)
    return tuple(results)
