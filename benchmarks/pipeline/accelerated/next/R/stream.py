"""Two scalar reports from a vector illustration property inspector."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


_KNOTS = 24
_LAYERS = 48
_SWITCHES = ("blur", "fill", "glow", "hide", "lock")


def _labels(names):
    """Order the raw names before quoting and skip gathers on ordered input."""
    ordered = tuple(sorted(names))
    gather = None
    if ordered != names:
        gather = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
    return [encode_basestring_ascii(name) for name in ordered], gather


class _Coordinates:
    """The inspector supplies display strings in the form '-12.375 pt'."""

    def __init__(self, names):
        labels, self.gather = _labels(names)
        # Even positions are fixed JSON, odd positions are raw box contents.
        parts = [""] * (2 * len(labels) + 1)
        parts[0] = "[[" + labels[0] + ',"'
        for i in range(1, len(labels)):
            parts[2 * i] = '"],[' + labels[i] + ',"'
        parts[-1] = '"]]\n'
        self.parts = parts

    def encode(self, values):
        if self.gather is not None:
            values = self.gather(values)
        self.parts[1::2] = values
        return "".join(self.parts).encode("ascii")


class _Switches:
    """All dynamic tokens occupy one byte in the output."""

    def __init__(self, names):
        labels, self.gather = _labels(names)
        rows = ["[" + name + ",?]" for name in labels]
        self.buffer = bytearray("[" + ",".join(rows) + "]\n", "ascii")
        self.translate = bytes.maketrans(b"\x00\x01", b"01")
        if len(set(map(len, rows))) == 1:
            # The first value is two places from the end of the first pair,
            # with one leading '['. Subsequent pairs have a comma between them.
            width = len(rows[0])
            self.column = slice(width - 1, None, width + 1)
        else:
            self.column = None
            self.offsets = []
            start = 1
            for row in rows:
                self.offsets.append(start + len(row) - 2)
                start += len(row) + 1
        self.previous = None
        self.reply = b""

    def encode(self, values):
        if values == self.previous:
            return self.reply
        ordered = values if self.gather is None else self.gather(values)
        if self.column is not None:
            self.buffer[self.column] = bytes(ordered).translate(self.translate)
        else:
            for offset, bit in zip(self.offsets, ordered):
                self.buffer[offset] = 48 + bit
        self.previous = values
        self.reply = bytes(self.buffer)
        return self.reply


def _outline(rng):
    # Rational points on a quarter circle, repeated around a scalloped shape.
    anchors = []
    side = _KNOTS // 4
    for k in range(_KNOTS):
        quadrant, j = divmod(k, side)
        x, y = side * side - j * j, 2 * side * j
        divisor = side * side + j * j
        for _ in range(quadrant):
            x, y = -y, x
        radius = (58000 if k % 3 == 0 else 75000) + rng.randrange(-2500, 2501)
        anchors.append((radius * x // divisor, radius * y // divisor))

    # Opposite handles derived from the two neighbouring anchors.
    points = []
    for i, (x, y) in enumerate(anchors):
        ax, ay = anchors[i - 1]
        bx, by = anchors[(i + 1) % _KNOTS]
        dx, dy = (bx - ax) // 6, (by - ay) // 6
        points.extend(((x, y), (x - dx, y - dy), (x + dx, y + dy)))
    return points


def _point_text(value):
    units, fraction = divmod(abs(value), 1000)
    sign = "-" if value < 0 else ""
    return f"{sign}{units}.{fraction:03d} pt"


def _turn(rng):
    names = tuple(f"Knot {i + 1:02d} · {part} {axis}" for i in range(_KNOTS)
                  for part in ("anchor", "in", "out") for axis in ("x", "y"))
    shape = _outline(rng)
    frames = []
    # Rotate by 2 atan(t / steps). Integer arithmetic rounds the displayed
    # coordinates to thousandths of a point without accumulating drift.
    steps = 150
    for t in range(steps + 1):
        c, s, d = steps * steps - t * t, 2 * t * steps, steps * steps + t * t
        boxes = []
        for x, y in shape:
            boxes.append(_point_text((c * x - s * y + d // 2) // d))
            boxes.append(_point_text((s * x + c * y + d // 2) // d))
        frames.append(tuple(boxes))
    return names, frames, _Coordinates


def _layers(rng):
    names = tuple(f"Path {i + 1:02d}/{key}" for i in range(_LAYERS) for key in _SWITCHES)
    state = []
    for _ in range(_LAYERS):
        state.extend((int(rng.randrange(8) == 0), int(rng.randrange(6) != 0),
                      int(rng.randrange(9) == 0), int(rng.randrange(10) == 0),
                      int(rng.randrange(8) == 0)))
    frames = []
    for tick in range(120):
        if tick % 24 == 6:  # Temporarily isolate eight paths, then restore visibility.
            visibility = state[3::5]
            start = rng.randrange(_LAYERS // 8) * 8
            state[3::5] = [int(not start <= i < start + 8) for i in range(_LAYERS)]
        elif tick % 24 == 7:
            state[3::5] = visibility
        elif tick % 8:  # Idle refreshes still need a full snapshot.
            key = rng.randrange(5)
            size = rng.choice((1, 1, 1, 4, 8, 12))
            start = size * rng.randrange(_LAYERS // size)
            group = [5 * i + key for i in range(start, start + size)
                     if key >= 3 or not state[5 * i + 4]]
            if group:
                flag = 1 - state[group[0]]
                for index in group:
                    state[index] = flag
        frames.append(tuple(state))
    return names, frames, _Switches


def cases(seed: int):
    rng = Random(seed)
    return {"path-rotation": _turn(rng), "layer-switches": _layers(rng)}
