"""Exact translated scores with packed reductions along contracted axes."""

from collections import Counter
from itertools import accumulate
from math import gcd
from operator import mul
from struct import pack, unpack

try:
    from math import sumprod
except ImportError:
    def sumprod(a, b):
        return sum(map(mul, a, b))


def _size(bits):
    return (bits + 7) // 8 if bits <= 32 else 8


def _digits(values, size, signed=False):
    """One little-endian field per sample, still accessible by byte range."""
    if size == 1 and not signed:
        return bytes(values)
    if type(values) is bytes:
        raw = bytearray(size * len(values))
        raw[::size] = values
        return raw
    code = ("", "B", "H", "I", "I", "", "", "", "Q")[size]
    raw = pack(f"<{len(values)}{code.lower() if signed else code}", *values)
    if size == 3:
        raw = bytearray(raw)
        del raw[3::4]
    return raw


def _read(raw, sign):
    value = int.from_bytes(raw, "little")
    if sign:
        mask = int.from_bytes(sign * (len(raw) // len(sign)), "little")
        return (value ^ mask) - mask
    return value


def _decode(value, size, span, signed=False, skip=0, rows=1):
    """The caller supplies exactly span fields, including any row gaps."""
    raw = value.to_bytes(size * span, "little")
    if size == 3:
        buf = bytearray(4 * span)
        buf[::4], buf[1::4], buf[2::4] = raw[::3], raw[1::3], raw[2::3]
        if signed:
            buf[3::4] = raw[2::3].translate(bytes(128) + b"\xff" * 128)
        raw, size = buf, 4
    code = ("", "B", "H", "", "I", "", "", "", "Q")[size]
    if signed:
        code = code.lower()
    if not skip or rows == 1:
        return unpack(f"<{span}{code}", raw)
    columns = (span + skip) // rows - skip
    line = f"{columns}{code}"
    return unpack("<" + (line + f"{size * skip}x") * (rows - 1) + line, raw)


def _panel(m, span, size):
    # Aim for at most half a panel of overlap. Avoid tiny integer products.
    goal = max(512 // size, 2 * span)
    return m if m <= 2 * goal else goal


def _middle(x, y, size, span, neg_x=False, neg_y=False, stride=1):
    """Sum packed correlations of stride lanes, retaining only valid shifts.

    y is already reversed. Both operands have a whole number of lanes.
    """
    m = len(y) // stride
    width = _panel(m, span, size)
    bits = size * 8
    sign = bytes(size - 1) + b"\x80" if neg_x or neg_y else None
    total = 0
    for lane in range(stride):
        a = x if stride == 1 else x[lane::stride]
        b = y if stride == 1 else y[stride - 1 - lane::stride]
        left = _digits(a, size, neg_x)
        right = _digits(b, size, neg_y)
        if width == m:
            total += _read(left, neg_x and sign) * _read(right, neg_y and sign)
            continue
        for start in range(0, m, width):
            stop = min(start + width, m)
            u = _read(left[start * size:(stop + span - 1) * size], neg_x and sign)
            v = _read(right[(m - stop) * size:(m - start) * size], neg_y and sign)
            total += (u * v) << ((width - (stop - start)) * bits)

    drop = (width - 1) * bits
    if sign:
        # A negative discarded suffix can borrow one unit from the first score.
        if drop:
            total += 1 << (drop - 1)
        mask = int.from_bytes(sign * span, "little")
        scores = ((total >> drop) + mask) ^ mask
    else:
        scores = total >> drop
    return scores & ((1 << (bits * span)) - 1)


def _spacing(values, origin, step=0):
    for v in values:
        step = gcd(step, v - origin)
        if step == 1:
            break
    return step


def _scalar(prices, power, starts, unique):
    m = len(power)
    if unique is not None and len(unique) < len(starts):
        values = {s: sumprod(prices[s:s + m], power) for s in unique}
        return tuple(map(values.__getitem__, starts))
    return tuple(sumprod(prices[s:s + m], power) for s in starts)


def _cost(prices, power, starts):
    m, q = len(power), len(starts)
    if not q or not m:
        return (0,) * q
    n = len(prices)
    ordered = q == n - m + 1 and starts == tuple(range(q))
    unique = None if ordered or q < 4 else set(starts)
    lo, end = (0, n - m) if ordered else (min(starts), max(starts))
    if lo == end:
        return (sumprod(prices[lo:lo + m], power),) * q
    demand = q if unique is None else len(unique)
    if demand * m <= 10 * (2 * m + end - lo):
        return _scalar(prices, power, starts, unique)
    span = end - lo + 1
    stride = 1
    if unique is not None and span >= 2 * demand - 1 and m >= 64:
        step = _spacing(unique, lo)
        if 1 < step <= m // 32:
            stride = step
            span = (end - lo) // step + 1

    low, high = min(power), max(power)
    if low == high:
        if low == 0:
            return (0,) * q
        prefix = tuple(accumulate(prices[lo:end + m], initial=0))
        return tuple(low * (prefix[s - lo + m] - prefix[s - lo]) for s in starts)
    x = prices[lo:end + m]
    small, large = min(x), max(x)
    if small == large:
        return (small * sum(power),) * q
    a, b = max(-small, large), max(-low, high)
    cx = cy = 0
    if a.bit_length() + b.bit_length() + m.bit_length() > 32:
        # Remove a large common origin before deciding whether fields fit.
        if 2 * (large - small) < a:
            cx, a, small = small, large - small, 0
        if 2 * (high - low) < b:
            cy, b, low = low, high - low, 0
        if a.bit_length() + b.bit_length() + m.bit_length() > 66:
            return _scalar(prices, power, starts, unique)
    signed = small < 0 or low < 0
    bits = (a * b * m).bit_length() + signed
    if bits > 64:
        return _scalar(prices, power, starts, unique)
    size = _size(bits)
    constant = cx * sum(power) if cx else 0
    if cx:
        x = tuple(v - cx for v in x)
    if cy:
        prefix = tuple(accumulate(x, initial=0))
        power = tuple(v - cy for v in power)
    if stride > 1:
        pad = (0,) * (-m % stride)
        x, power = tuple(x) + pad, tuple(power) + pad
    value = _middle(x, power[::-1], size, span, small < 0, low < 0, stride)
    scores = _decode(value, size, span, signed)
    if cy:
        return tuple(scores[(s - lo) // stride] + constant +
                     cy * (prefix[s - lo + m] - prefix[s - lo]) for s in starts)
    if constant:
        scores = tuple(score + constant for score in scores)
    if ordered:
        return scores
    if stride == 1 and not lo:
        return tuple(map(scores.__getitem__, starts))
    return tuple(scores[(s - lo) // stride] for s in starts)


def _journey(a, b):
    top, last = max(a), max(b)
    length = top + last + 1
    step, x, y = 1, 0, 0
    if length > 2 * (len(a) + len(b)):
        x, y = min(a), min(b)
        step = _spacing(a, x)
        if step != 1:
            step = _spacing(b, y, step) or 1
    n, m = (top - x) // step + 1, (last - y) // step + 1
    pairs = len(a) * len(b)
    if n + m > 12 * (len(a) + len(b)) or pairs.bit_length() > 64:
        out = [0] * length
        second = tuple(Counter(b).items())
        for u, cu in Counter(a).items():
            for v, cv in second:
                out[u + v] += cu * cv
        return tuple(out)

    def histogram(values, count, origin):
        hist = [0] * count
        if not origin and step == 1:
            for v in values:
                hist[v] += 1
        else:
            for v in values:
                hist[(v - origin) // step] += 1
        return hist

    left, right = histogram(a, n, x), histogram(b, m, y)
    bound = pairs
    if pairs >= 65536:
        bound = min(max(left) * len(b), max(right) * len(a))
    size = _size(bound.bit_length())
    product = (int.from_bytes(_digits(left, size), "little") *
               int.from_bytes(_digits(right, size), "little"))
    bins = _decode(product, size, n + m - 1)
    if len(bins) == length:
        return bins
    out = [0] * length
    out[x + y::step] = bins
    return tuple(out)


def _box(value, count, bits):
    """Multiply by a geometric series with count terms."""
    if count == 1:
        return value
    if bits <= 24 and count >= 8:
        return ((value << (bits * count)) - value) // ((1 << bits) - 1)
    tail = 0
    while count > 1:
        if count & 1:
            tail = value + (tail << bits)
        value += value << bits
        count //= 2
        bits *= 2
    return value + (tail << bits)


def _squares(image, size, center):
    # At base 65536, finite differences of squares give a linear ramp.
    # Recover the ramp and then the square table by exact scalar division.
    top = 1 << (16 * 256)
    ones = (top - 1) // 65535 - 1
    ramp = (255 * top - ones) // 65535
    squares = (65025 * top - 2 * ramp + ones) // 65535
    if center:
        squares += center * center * (ones + 1) - 2 * center * ramp
    table = squares.to_bytes(512, "little")
    digits = bytearray(size * len(image))
    digits[::size] = image.translate(table[::2])
    digits[1::size] = image.translate(table[1::2])
    return int.from_bytes(digits, "little")


def _transpose(data, width, height):
    if height >= width:
        return b"".join(data[i::width] for i in range(width))
    out = bytearray(len(data))
    for i in range(height):
        out[i::height] = data[i * width:(i + 1) * width]
    return bytes(out)


def _patch(width, image, w, patch):
    n, area = len(image), len(patch)
    height, h = n // width, area // w
    rows, columns = height - h + 1, width - w + 1
    if area == 1:
        p = patch[0]
        if n >= 64:
            return _decode(_squares(image, 2, p), 2, n)
        return tuple((v - p) ** 2 for v in image)
    bound = 65025 * area
    if rows * columns * area <= 2 * n or bound.bit_length() > 64:
        norm = sumprod(patch, patch)
        strips = [patch[i:i + w] for i in range(0, area, w)]
        out = []
        for y in range(rows):
            for x in range(columns):
                pos, score = y * width + x, norm
                for strip in strips:
                    row = image[pos:pos + w]
                    score += sumprod(row, row) - 2 * sumprod(row, strip)
                    pos += width
                out.append(score)
        return tuple(out)

    size = _size(bound.bit_length())
    m = (h - 1) * width + w
    alt = (w - 1) * height + h
    flat = patch.count(patch[0]) == area
    if not flat and 3 * alt < _panel(m, n - m + 1, size):
        scores = _patch(height, _transpose(image, width, height),
                        h, _transpose(patch, w, h))
        out = [0] * len(scores)
        if rows <= columns:
            for y in range(rows):
                out[y * columns:(y + 1) * columns] = scores[y::rows]
        else:
            for x in range(columns):
                out[x::columns] = scores[x * rows:(x + 1) * rows]
        return tuple(out)

    span, bits = n - m + 1, 8 * size
    horizontal = _box(_squares(image, size, patch[0] if flat else 0), w, bits)
    norms = _box(horizontal, h, bits * width)
    norms = (norms >> (bits * (m - 1))) & ((1 << (bits * span)) - 1)
    if not flat:
        rev = patch[::-1]
        if h != 1 and w != width:
            rev = bytes(width - w).join(rev[i:i + w] for i in range(0, area, w))
        dots = _middle(image, rev, size, span)
        norm = sumprod(patch, patch)
        norms += int.from_bytes(norm.to_bytes(size, "little") * span, "little") - 2 * dots
    return _decode(norms, size, span, False, w - 1, rows)


def improved(payload):
    kind = payload[0]
    if kind == "cost":
        return _cost(*payload[1:])
    if kind == "journey":
        return _journey(*payload[1:])
    if kind == "patch":
        return _patch(*payload[1:])
    raise ValueError("unknown application")
