"""Exact sum of squared tray-to-rack approach distances."""

try:
    from math import sumprod as _dot
except ImportError:  # Python 3.10 and 3.11
    from operator import mul

    def _dot(xs, ys):
        return sum(map(mul, xs, ys))


_DX = ("-", ("-", 600000, ("col", 1, 1)), ("col", 0, 0))
_DY = ("-", ("+", 80000, ("col", 1, 0)), ("col", 0, 1))
_DZ = ("-", ("+", ("col", 1, 2), ("col", 1, 3)), ("+", ("col", 0, 2), ("col", 0, 3)))
_SCHEMA = ("+", ("+", ("*", _DX, _DX), ("*", _DY, _DY)), ("*", _DZ, _DZ))


def _summary(rows):
    if len(rows) < 32:
        sx = sy = sz = norm = 0
        for x, y, seat, clearance in rows:
            z = seat + clearance
            sx += x
            sy += y
            sz += z
            norm += x * x + y * y + z * z
        return sx, sy, sz, norm

    # Reuse each coordinate vector for both exact integer reductions.
    axis = [row[0] for row in rows]
    sx = sum(axis)
    norm = _dot(axis, axis)
    axis = [row[1] for row in rows]
    sy = sum(axis)
    norm += _dot(axis, axis)
    axis = [seat + gap for _, _, seat, gap in rows]
    return sx, sy, sum(axis), norm + _dot(axis, axis)


def solve(tables, expr):
    if expr != _SCHEMA or len(tables) < 2:
        raise ValueError("Expected the squared tray-to-rack distance expression")
    n, m = len(tables[0]), len(tables[1])
    if not n or not m:
        return 0
    copies = 1
    if len(tables) > 2:
        for extra in tables[2:]:
            copies *= len(extra)
        if not copies:
            return 0

    x, y, z, tray_norm = _summary(tables[0])
    a, b, h, rack_norm = _summary(tables[1])
    # Rotate (a, b) to (-b, a), then translate every rack point.
    rx = 600000 * m - b
    ry = 80000 * m + a
    rack_norm += 600000 * (rx - b) + 80000 * (ry + a)
    cross = x * rx + y * ry + z * h
    return copies * (m * tray_norm + n * rack_norm - 2 * cross)
