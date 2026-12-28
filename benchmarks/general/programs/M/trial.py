"""Exact products shared by batches of translated integer dot products."""

from collections import Counter
from itertools import accumulate
from operator import mul, sub
from random import Random
from struct import Struct


def label():
    return ("Kiln energy costs at possible start times",
            "Travel time distribution for independent journey legs",
            "Grayscale patch search by squared pixel difference",
            "Energy costs for a few permitted starts across a week")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def energy(days):
        prices = []
        for t in range(days * 288):
            hour = t % 288 // 12
            rate = -12 if 11 <= hour < 14 else 155 if 17 <= hour < 21 else 63
            prices.append(rate + pick(37) - 18)
        power = tuple(7 + min(i, 16, 95 - i) * 3 + pick(11) for i in range(96))
        if days == 1:
            starts = tuple(range(len(prices) - len(power) + 1))
        else:
            starts = tuple(96 * i + pick(48) for i in range(3 * days - 1))
        return "cost", tuple(prices), power, starts

    first = energy(1)
    left = tuple(8 + pick(51) + pick(63) for _ in range(144))
    right = tuple(4 + pick(56) + pick(69) for _ in range(156))
    width, height, w, h = 20, 19, 9, 8
    image = bytes(20 + (13*x + 7*y + x*y) % 174 + pick(42)
                  for y in range(height) for x in range(width))
    at = pick(height - h + 1) * width + pick(width - w + 1)
    patch = bytes(image[at + row * width + col] + pick(15) - 7
                  for row in range(h) for col in range(w))
    return {"first": first,
            "second": ("journey", left, right),
            "third": ("patch", width, image, w, patch),
            "adverse": energy(7)}


def direct(payload):
    kind = payload[0]
    if kind == "cost":
        _, price, power, starts = payload
        m = len(power)
        return tuple(sum(x * y for x, y in zip(price[s:s + m], power)) for s in starts)
    if kind == "journey":
        _, a, b = payload
        counts = [0] * (max(a) + max(b) + 1)
        for x in a:
            for y in b:
                counts[x + y] += 1
        return tuple(counts)
    _, width, image, w, patch = payload
    strips = [patch[i:i+w] for i in range(0, len(patch), w)]
    result = []
    for y in range(len(image) // width - len(strips) + 1):
        for x in range(width - w + 1):
            start = y * width + x
            total = 0
            for row in strips:
                for p, q in zip(image[start:start+w], row):
                    d = p - q
                    total += d * d
                start += width
            result.append(total)
    return tuple(result)


def _scalar(a, b, starts):
    """Valid starts, or every partial and full shift if starts is None."""
    n, m = len(a), len(b)
    if starts is None:
        return tuple(sum(map(mul, a[max(0, i):i+m], b[max(0, -i):n-i]))
                     for i in range(1 - m, n))
    return tuple(sum(map(mul, a[i:i+m], b)) for i in starts)


def _encode(values, size, code, sign):
    if type(values) is bytes:
        # Each coefficient is already one unsigned byte. Spread out its digits.
        raw = bytearray(size * len(values))
        raw[::size] = values
        return int.from_bytes(raw, "little")
    raw = Struct(f"<{len(values)}{code}").pack(*values)
    x = int.from_bytes(raw, "little")
    if sign:
        mask = int.from_bytes(sign * len(values), "little")
        x = (x ^ mask) - mask
    return x


def _packed(a, b, starts):
    """Encode two integer polynomials, multiply once and extract exact scores."""
    n, m = len(a), len(b)
    work = n * m if starts is None else m * len(starts)
    if work <= 6 * (n + m):
        return _scalar(a, b, starts)

    low, high = (0, 255) if type(a) is bytes else (min(a), max(a))
    lower, upper = (0, 255) if type(b) is bytes else (min(b), max(b))
    x, y = max(-low, high), max(-lower, upper)
    signed = low < 0 or lower < 0
    bits = max(x, y, min(n, m) * x * y).bit_length() + signed
    if bits > 64:
        return _scalar(a, b, starts)
    if bits <= 8:
        size, code = 1, "b"
    elif bits <= 16:
        size, code = 2, "h"
    elif bits <= 32:
        size, code = 4, "i"
    else:
        size, code = 8, "q"
    if signed:
        sign = bytes(size - 1) + b"\x80"
    else:
        sign = None
        code = code.upper()

    value = _encode(a, size, code, sign) * _encode(b[::-1], size, code, sign)
    count = n + m - 1
    if signed:
        mask = int.from_bytes(sign * count, "little")
        value = (value + mask) ^ mask
    raw = value.to_bytes(size * count, "little")
    scores = Struct(f"<{count}{code}").unpack(raw)
    if starts is None:
        return scores
    return tuple(scores[i + m - 1] for i in starts)


def _histogram(observations):
    counts = [0] * (max(observations) + 1)
    for x in observations:
        counts[x] += 1
    return counts


def _batch(payload, dots):
    kind = payload[0]
    if kind == "cost":
        return dots(*payload[1:])
    if kind == "journey":
        _, a, b = payload
        return dots(_histogram(a), _histogram(b)[::-1], None)

    _, width, image, w, patch = payload
    h = len(patch) // w
    starts = [y * width + x for y in range(len(image) // width - h + 1)
              for x in range(width - w + 1)]
    # Insert zeros between rows so one dot spans a rectangular image window.
    kernel = bytes(width - w).join(patch[i:i+w] for i in range(0, len(patch), w))
    products = dots(image, kernel, starts)

    # Each squared error is the sum of both squared norms minus twice the dot.
    patch_norm = sum(map(mul, patch, patch))
    prefix = list(accumulate(map(mul, image, image), initial=0))
    columns = [0] * width
    for i, row_sum in enumerate(map(sub, prefix[w:], prefix)):
        columns.append(columns[i] + row_sum)
    jump = width * h
    return tuple(patch_norm + columns[i+jump] - columns[i] - 2 * p
                 for i, p in zip(starts, products))


def strong(payload):
    if payload[0] == "journey":
        # Multiply only pairs of durations actually observed on the two legs.
        _, a, b = payload
        left, right = Counter(a), Counter(b)
        counts = [0] * (max(left) + max(right) + 1)
        other = tuple(right.items())
        for x, nx in left.items():
            for y, ny in other:
                counts[x + y] += nx * ny
        return tuple(counts)
    return _batch(payload, _scalar)


def optimized(payload):
    return _batch(payload, _packed)
