"""Independent integer reductions for translated sums and image comparisons."""

from collections import Counter
from itertools import accumulate, repeat
from operator import add, mul, sub
from struct import pack, unpack

try:
    from math import sumprod
except ImportError:
    def sumprod(a, b):
        return sum(map(mul, a, b))


def _spread(data, size):
    """Place a byte or unsigned short in each nonnegative radix digit."""
    if type(data) is not bytes:
        code = "H" if size == 2 else "Q" if size == 8 else "I"
        raw = pack(f"<{len(data)}{code}", *data)
        if size == 3:
            raw = bytearray(raw)
            del raw[3::4]
        return int.from_bytes(raw, "little")
    if size == 1:
        return int.from_bytes(data, "little")
    buf = bytearray(size * len(data))
    buf[::size] = data
    return int.from_bytes(buf, "little")


def _decode(buf, size, columns, rows=1, skip=0):
    """Unpack a rectangle of digits, ignoring invalid horizontal offsets."""
    if size == 3:
        padded = bytearray(len(buf) // 3 * 4)
        padded[::4] = buf[::3]
        padded[1::4] = buf[1::3]
        padded[2::4] = buf[2::3]
        buf, size = padded, 4
    code = "B" if size == 1 else "H" if size == 2 else "I" if size == 4 else "Q"
    if not skip or rows == 1:
        return unpack(f"<{columns * rows}{code}", buf)
    row = f"{columns}{code}"
    return unpack("<" + (row + f"{skip * size}x") * (rows - 1) + row, buf)


def _normalize(values):
    """Translate each operand to a byte or short range when possible."""
    lo, hi = min(values), max(values)
    if 0 <= lo and hi <= 255:
        return 0, hi, bytes(values)
    if hi - lo <= 255:
        return lo, hi - lo, bytes(map(sub, values, repeat(lo)))
    if 0 <= lo and hi <= 65535:
        return 0, hi, tuple(values)
    if hi - lo <= 65535:
        return lo, hi - lo, tuple(map(sub, values, repeat(lo)))
    return None


def _cost(prices, power, starts):
    n, m = len(prices), len(power)
    if not m or not starts:
        return (0,) * len(starts)
    # The timetable can be long even when requests form a single short batch.
    lo, hi = 0, n
    if len(starts) < n - m + 1:
        lo, hi = min(starts), max(starts) + m
        if hi - lo == m:
            return (sumprod(prices[lo:hi], power),) * len(starts)
    if len(starts) * m <= 10 * (hi - lo + m):
        return tuple(sumprod(prices[s:s + m], power) for s in starts)
    if hi - lo < n:
        prices, n = prices[lo:hi], hi - lo
        starts = tuple(map(sub, starts, repeat(lo)))

    left, right = _normalize(prices), _normalize(power)
    if left is None or right is None:
        return tuple(sumprod(prices[s:s + m], power) for s in starts)

    # A = a + c and B = b + d. Reuse sum(b) for the constant correction.
    c, high, a = left
    d, peak, b = right
    mass = sum(b)
    bound = max(high * mass, high, peak)
    size = max(1, (bound.bit_length() + 7) // 8)
    if size > 8:
        return tuple(sumprod(prices[s:s + m], power) for s in starts)
    if size > 4:
        size = 8
    product = _spread(a, size) * _spread(b[::-1], size)
    raw = product.to_bytes(size * (n + m - 1), "little")
    values = _decode(raw[(m - 1) * size:n * size], size, n - m + 1)
    constant = c * mass
    if d:
        prefix = tuple(accumulate(prices, initial=0))
        return tuple(values[s] + constant + d * (prefix[s + m] - prefix[s]) for s in starts)
    if len(starts) != len(values) or starts != tuple(range(len(values))):
        values = tuple(map(values.__getitem__, starts))
    return tuple(map(add, values, repeat(constant))) if constant else values


def _counts(data, length, code):
    hist = [0] * length
    for t in data:
        hist[t] += 1
    return int.from_bytes(pack(f"<{length}{code}", *hist), "little")


def _journey(a, b):
    n, m = max(a) + 1, max(b) + 1
    pairs = len(a) * len(b)
    length = n + m - 1
    offset = 0
    limit = 16 * (len(a) + len(b))
    if length > limit or pairs >= 1 << 64:
        # A large common delay need not inflate either factor.
        x0, y0 = min(a), min(b)
        if length - x0 - y0 > limit or pairs >= 1 << 64:
            out = [0] * length
            right = tuple(Counter(b).items())
            for x, count in Counter(a).items():
                for y, times in right:
                    out[x + y] += count * times
            return tuple(out)
        a, b = map(sub, a, repeat(x0)), map(sub, b, repeat(y0))
        n, m, offset = n - x0, m - y0, x0 + y0
        length -= offset
    # Every output bin is bounded by the total number of ordered pairs.
    if pairs < 256:
        size, code = 1, "B"
    elif pairs < 65536:
        size, code = 2, "H"
    elif pairs < 1 << 32:
        size, code = 4, "I"
    else:
        size, code = 8, "Q"
    product = _counts(a, n, code) * _counts(b, m, code)
    bins = unpack(f"<{length}{code}", product.to_bytes(size * length, "little"))
    return (0,) * offset + bins if offset else bins


def _repeat_sum(value, count, step):
    """Multiply by 1 + x + ... + x**(count-1), with x = 2**step."""
    extra = 0
    while count > 1:
        if count & 1:
            extra = (extra << step) + value
        value += value << step
        count >>= 1
        step <<= 1
    return value + (extra << step)


def _few(width, image, w, patch, rows, columns):
    strips = [patch[i:i + w] for i in range(0, len(patch), w)]
    result = []
    norm = sumprod(patch, patch)
    for r in range(rows):
        for c in range(columns):
            pos, error = r * width + c, norm
            for line in strips:
                window = image[pos:pos + w]
                error += sumprod(window, window) - 2 * sumprod(window, line)
                pos += width
            result.append(error)
    return tuple(result)


def _square_digits(image, size):
    n = len(image)
    if n >= 256:
        # Build this call's two byte translations once for all pixels.
        levels = range(256)
        squares = pack("<256H", *map(mul, levels, levels))
        raw = bytearray(size * n)
        raw[::size] = image.translate(squares[::2])
        raw[1::size] = image.translate(squares[1::2])
    else:
        # Fewer than 256 pixels imply a three-byte error bound.
        raw = bytearray(pack(f"<{n}I", *map(mul, image, image)))
        del raw[3::4]
    return int.from_bytes(raw, "little")


def _patch(width, image, w, patch):
    n, area = len(image), len(patch)
    h = area // w
    rows, columns = n // width - h + 1, width - w + 1
    if area == 1:
        target = patch[0]
        return tuple((v - target) ** 2 for v in image)
    if rows * columns * area <= 2 * n:
        return _few(width, image, w, patch, rows, columns)

    bound = area * 65025
    size = 3 if bound < 1 << 24 else 4 if bound < 1 << 32 else 8
    if bound >= 1 << 64:
        return _few(width, image, w, patch, rows, columns)
    m = (h - 1) * width + w
    flipped = patch[::-1]
    if w == width or h == 1:
        kernel = _spread(flipped, size)
    else:
        # Fill by columns or rows, whichever needs fewer slice assignments.
        buf = bytearray(m * size)
        if w < h:
            for x in range(w):
                buf[x * size::width * size] = flipped[x::w]
        else:
            for y in range(h):
                pos = y * width * size
                buf[pos:pos + w * size:size] = flipped[y * w:(y + 1) * w]
        kernel = int.from_bytes(buf, "little")
    dots = _spread(image, size) * kernel

    # Do the entire squared-error calculation before decoding any digit.
    squares = _square_digits(image, size)
    horizontal = _repeat_sum(squares, w, 8 * size)
    norms = _repeat_sum(horizontal, h, 8 * width * size)
    count = n + m - 1
    base = sumprod(patch, patch).to_bytes(size, "little")
    errors = norms + int.from_bytes(base * count, "little") - (dots << 1)
    raw = errors.to_bytes(count * size, "little")
    return _decode(raw[(m - 1) * size:n * size], size, columns, rows, w - 1)


def competitor(payload):
    """Return every requested integer in the application's original order."""
    kind = payload[0]
    if kind == "cost":
        return _cost(*payload[1:])
    if kind == "journey":
        return _journey(*payload[1:])
    if kind == "patch":
        return _patch(*payload[1:])
    raise ValueError("unknown application")
