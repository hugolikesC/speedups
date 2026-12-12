"""Exact minimum and maximum over sliding rectangles, with no dependencies.

Use extrema(rows, height, width) for arbitrary numeric rows. The streaming
variant is iter_extrema. Use packed_u8 for a flat buffer of 8-bit samples.
"""

from __future__ import annotations

from collections import deque
from typing import Iterator, NamedTuple


class Extrema(NamedTuple):
    minimum: list
    maximum: list


class Planes(NamedTuple):
    """Two tightly packed, row-major byte planes."""
    rows: int
    cols: int
    minimum: bytes
    maximum: bytes

    def as_rows(self) -> Extrema:
        def split(plane):
            return [list(plane[i:i+self.cols]) for i in range(0, len(plane), self.cols)]
        return Extrema(split(self.minimum), split(self.maximum))


def _positive(value, label):
    if type(value) is not int:
        raise TypeError(label + " must be an integer")
    if value <= 0:
        raise ValueError(label + " must be positive")
    return value


def _geometry(height, width, border, anchor):
    _positive(height, "height")
    _positive(width, "width")
    if border == "valid":
        if anchor is not None:
            raise ValueError("valid windows are indexed at their top left")
        return False, 0, 0
    if border not in ("edge", "constant"):
        raise ValueError("border must be valid, edge or constant")
    if anchor is None:
        return True, height // 2, width // 2
    if not isinstance(anchor, (tuple, list)) or len(anchor) != 2:
        raise TypeError("anchor must be a pair (row, column)")
    ay, ax = anchor
    if type(ay) is not int or type(ax) is not int:
        raise TypeError("anchor coordinates must be integers")
    if not (0 <= ay < height and 0 <= ax < width):
        raise ValueError("anchor outside window")
    return True, ay, ax


def _horizontal(row, width, size, ax, constant, fill):
    """Slide to the right, admitting and retiring each column once."""
    if width == 1:
        return list(row), list(row)
    n = len(row)
    minima, maxima = deque(), deque()
    low = []
    high = []
    incoming = 0
    for col in range(size):
        left = col - ax
        right = left + width
        stop = right if right <= n else n
        while incoming < stop:
            value = row[incoming]
            while minima and row[minima[-1]] > value:
                minima.pop()
            while maxima and row[maxima[-1]] < value:
                maxima.pop()
            minima.append(incoming)
            maxima.append(incoming)
            incoming += 1
        while minima[0] < left:
            minima.popleft()
        while maxima[0] < left:
            maxima.popleft()
        a = row[minima[0]]
        b = row[maxima[0]]
        if constant and (left < 0 or right > n):
            if fill < a:
                a = fill
            if fill > b:
                b = fill
        low.append(a)
        high.append(b)
    return low, high


def _vertical_output(minima, maxima, top, padded, fill):
    low, high = [], []
    for q, r in zip(minima, maxima):
        while q[0][0] < top:
            q.popleft()
        while r[0][0] < top:
            r.popleft()
        a, b = q[0][1], r[0][1]
        low.append(fill if padded and fill < a else a)
        high.append(fill if padded and fill > b else b)
    return Extrema(low, high)


def iter_extrema(rows, height: int, width: int, *,
                 border: str = "valid", anchor=None, fill=0) -> Iterator[Extrema]:
    """Yield a pair of minimum/maximum rows as soon as each is available.

    Accepts a one-pass iterable of nonempty, equal-length numeric rows.
    'valid' emits only complete windows. 'edge' and 'constant' emit one
    result per input pixel. The default anchor is (height//2, width//2).
    Validation happens as the rows are consumed.
    """
    same, ay, ax = _geometry(height, width, border, anchor)
    constant = border == "constant"
    if constant and fill != fill:
        raise ValueError("NaN fill")
    count = produced = 0
    for i, row in enumerate(rows):
        if not hasattr(row, "__len__") or not hasattr(row, "__getitem__"):
            row = tuple(row)
        if i == 0:
            cols = len(row)
            if cols == 0 or (not same and width > cols):
                raise ValueError("empty row or no complete horizontal window")
            size = cols if same else cols - width + 1
            if height > 1:
                minima = [deque() for _ in range(size)]
                maxima = [deque() for _ in range(size)]
        elif len(row) != cols:
            raise ValueError("rows have unequal lengths")
        if not isinstance(row, (bytes, bytearray)) and any(v != v for v in row):
            raise ValueError("NaN sample")
        count = i + 1
        low, high = _horizontal(row, width, size, ax, constant, fill)
        if height == 1:
            yield Extrema(low, high)
            produced += 1
            continue
        for q, r, a, b in zip(minima, maxima, low, high):
            while q and q[-1][1] > a:
                q.pop()
            while r and r[-1][1] < b:
                r.pop()
            q.append((i, a))
            r.append((i, b))
        if count >= height - ay:
            top = count - height
            yield _vertical_output(minima, maxima, top, constant and top < 0, fill)
            produced += 1
    if not count:
        raise ValueError("empty input")
    if not same and count < height:
        raise ValueError("no complete vertical window")
    if same and height > 1:
        # All remaining windows cross the lower boundary. Reusing the
        # existing queues avoids inventing or storing any padding rows.
        for y in range(produced, count):
            yield _vertical_output(minima, maxima, y - ay, constant, fill)


def extrema(rows, height: int, width: int, *,
            border: str = "valid", anchor=None, fill=0) -> Extrema:
    """Return two lists of rows. See iter_extrema for border conventions."""
    low, high = [], []
    for a, b in iter_extrema(rows, height, width, border=border, anchor=anchor, fill=fill):
        low.append(a)
        high.append(b)
    return Extrema(low, high)


def _valid_u8(data, rows, cols, height, width):
    for n, name in ((rows, "rows"), (cols, "cols"), (height, "height"), (width, "width")):
        _positive(n, name)
    if height > rows or width > cols:
        raise ValueError("no complete windows")
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("expected a tightly packed bytes or bytearray buffer")
    if len(data) != rows * cols:
        raise ValueError("buffer size does not match rows times cols")
    return rows - height + 1, cols - width + 1


_INVERT = bytes(range(255, -1, -1))


def _tile(data, rows, cols, height, width):
    """Minimum of paired lanes x and (255 - x) via guarded subtraction."""
    total = rows * cols
    src = bytearray(4 * total)
    src[::4] = data
    src[2::4] = data.translate(_INVERT)
    x = int.from_bytes(src, "little")
    del src
    guards = int.from_bytes(b"\0\1" * (2 * total), "little")
    for length, stride in ((width, 32), (height, 32 * cols)):
        done = 1
        while done < length:
            step = min(done, length - done)
            y = x >> (stride * step)
            flags = ((x | guards) - y) & guards
            choose_y = flags - (flags >> 8)
            x ^= (x ^ y) & choose_y
            done += step
    # Horizontal wrap into the following row affects only discarded lanes.
    out_rows = rows - height + 1
    out_cols = cols - width + 1
    result = x.to_bytes(4 * total, "little")
    if cols == out_cols:
        stop = out_rows * cols * 4
        return result[:stop:4], result[2:stop:4].translate(_INVERT)
    a = bytearray()
    b = bytearray()
    for pos in range(0, out_rows * cols * 4, cols * 4):
        stop = pos + 4 * out_cols
        a.extend(result[pos:stop:4])
        b.extend(result[pos + 2:stop:4])
    return bytes(a), bytes(b).translate(_INVERT)


def packed_u8(data: bytes, rows: int, cols: int, height: int, width: int, *,
              tile_pixels: int = 65536) -> Planes:
    """Compute valid byte-valued windows using Python arbitrary-precision integers.

    tile_pixels is a soft input tile target. A tile always holds at least
    one window. For height > 1 the target grows to allow efficient overlap.
    """
    nr, nc = _valid_u8(data, rows, cols, height, width)
    _positive(tile_pixels, "tile_pixels")
    if width == height == 1:
        raw = bytes(data)
        return Planes(rows, cols, raw, raw)
    # Each tile emits at least 'height' rows except possibly the last one.
    # This keeps total input read below twice the original number of rows.
    output_step = max(height, tile_pixels // cols - height + 1)
    if nr <= output_step:
        a, b = _tile(data, rows, cols, height, width)
        return Planes(nr, nc, a, b)
    low, high = bytearray(), bytearray()
    for top in range(0, nr, output_step):
        stop = min(top + output_step, nr) + height - 1
        a, b = _tile(data[top * cols:stop * cols], stop - top, cols, height, width)
        low.extend(a)
        high.extend(b)
    return Planes(nr, nc, bytes(low), bytes(high))
