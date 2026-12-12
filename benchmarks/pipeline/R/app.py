"""Motion-capture telemetry for four flexible strips on a test rig."""
import json
from math import isqrt
from operator import itemgetter, mul, sub
from random import Random


_STRIPS = 4
_MARKERS = 12
_STRIDE = 3 * _MARKERS


def _wave(tick, half_period, amplitude):
    """Smooth alternating parabolic half-cycles in integer micrometres."""
    t = tick % (2 * half_period)
    sign = 1
    if t >= half_period:
        t -= half_period
        sign = -1
    return sign * (4 * amplitude * t * (half_period - t) // (half_period * half_period))


def _recording(seed):
    rng = Random(seed)
    phases = [rng.randrange(120) for _ in range(_STRIPS)]

    def capture(tick):
        coordinates = []
        for strip, phase in enumerate(phases):
            t = tick + phase
            translation = _wave(t, 60, 45000)
            for m in range(_MARKERS):
                x = (2 * m - (_MARKERS - 1)) * 50000 + translation
                y = (2 * strip - (_STRIPS - 1)) * 160000 + _wave(t - 2 * m, 30, 35000)
                z = 1000000 + _wave(t + m, 24, 24000)
                coordinates.extend((x + rng.randint(-30, 30), y + rng.randint(-30, 30),
                                    z + rng.randint(-30, 30)))
        return tuple(coordinates)

    initial = previous = capture(0)
    frames = [{}]
    for tick in range(1, 120):
        current = capture(tick)
        frames.append({i: v for i, v in enumerate(current) if previous[i] != v})
        previous = current
    return initial, frames


def _total(*numbers):
    return sum(numbers)


def _mean(*numbers):
    return sum(numbers) // len(numbers)


def case(seed: int):
    initial, frames = _recording(seed)
    nodes, targets, names = [], [], []

    def add(fn, *parents):
        index = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return index

    def distance(left, right):
        squares = []
        for axis in range(3):
            delta = add(sub, right + axis, left + axis)
            squares.append(add(mul, delta, delta))
        return add(isqrt, add(_total, *squares))

    def emit(strip, metric, index):
        names.append(f"strip-{strip + 1}/{metric} (µm)")
        targets.append(index)

    for strip in range(_STRIPS):
        base = strip * _STRIDE
        gaps = []
        for m in range(1, _MARKERS):
            right = base + 3 * m
            gaps.append(distance(right - 3, right))
            emit(strip, f"gap-{m}", gaps[-1])
        emit(strip, "path", add(_total, *gaps))
        emit(strip, "largest-gap", add(max, *gaps))
        emit(strip, "span", distance(base, base + _STRIDE - 3))
        for axis, label in enumerate("xyz"):
            emit(strip, "mean-" + label, add(_mean, *range(base + axis, base + _STRIDE, 3)))

    return initial, tuple(nodes), tuple(targets), tuple(names), frames


def _measure(coords):
    """Recompute the full metric vector in physical strip and marker order."""
    out = []
    for start in range(0, len(coords), _STRIDE):
        end = start + _STRIDE
        x, y, z = coords[start:end:3], coords[start + 1:end:3], coords[start + 2:end:3]
        gaps = []
        for j in range(1, _MARKERS):
            dx, dy, dz = x[j] - x[j - 1], y[j] - y[j - 1], z[j] - z[j - 1]
            gaps.append(isqrt(dx * dx + dy * dy + dz * dz))
        dx, dy, dz = x[-1] - x[0], y[-1] - y[0], z[-1] - z[0]
        span = isqrt(dx * dx + dy * dy + dz * dz)
        out.extend(gaps)
        out.extend((sum(gaps), max(gaps), span, sum(x) // _MARKERS,
                    sum(y) // _MARKERS, sum(z) // _MARKERS))
    return out


class _Direct:
    def __init__(self, initial, names):
        self.coords = list(initial)
        labels, order = zip(*sorted((name, i) for i, name in enumerate(names)))
        self.select = itemgetter(*order)
        # Quote after sorting. Escape literal percent signs in the static text,
        # leaving exactly one decimal integer placeholder per output.
        quoted = [json.dumps(label, ensure_ascii=True).replace("%", "%%") for label in labels]
        rows = ",".join(f"[{label},%d]" for label in quoted)
        self.layout = ("[" + rows + "]\n").encode("ascii")

    def apply(self, edits):
        coords = self.coords
        for index, replacement in edits.items():
            coords[index] = replacement
        return self.layout % self.select(_measure(coords))


def direct(initial, names):
    return _Direct(initial, names)
