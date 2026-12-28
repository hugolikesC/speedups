"""Batch transforms using native byte operations and bounded gap coalescing."""

from bisect import bisect_left
from itertools import accumulate, compress


def _bands(pairs, gap):
    """Yield source strips. A short unused gap can be cheaper than a new strip."""
    group = []
    end = -gap - 1
    for pair in sorted(pairs):
        a, b = pair
        if a == b:
            continue
        if a > end + gap:
            if group:
                yield start, end, group
            start, end, group = a, b, []
        elif b > end:
            end = b
        group.append(pair)
    if group:
        yield start, end, group


def _pixels(source, palette, answers):
    colors = b"".join(palette)
    red, green, blue = colors[::3], colors[1::3], colors[2::3]
    for start, end, group in _bands(answers, 64):
        strip = source[start:end]
        if len(strip) < 32:
            packed = b"".join(map(palette.__getitem__, strip))
        else:
            planes = bytearray(3 * len(strip))
            planes[::3] = strip.translate(red)
            planes[1::3] = strip.translate(green)
            planes[2::3] = strip.translate(blue)
            packed = bytes(planes)
        offset = start * 3
        for pair in group:
            answers[pair] = packed[3 * pair[0] - offset:3 * pair[1] - offset]


def _crossings(source, threshold, answers):
    below = bytes(threshold)
    flags = below + b"\x01" * (256 - threshold)
    for start, end, group in _bands(answers, 32):
        first = max(1, start)
        binary = source[first - 1:end].translate(flags)
        bits = int.from_bytes(binary, "little")
        # Byte k compares sample first+k to its predecessor. The translated
        # samples only use the low bit of each byte, so lanes stay independent.
        rising = ((bits >> 8) & ~bits).to_bytes(end - first, "little")
        events = tuple(compress(range(first, end), rising))
        if len(group) == 1:
            answers[group[0]] = events
            continue
        for pair in group:
            a, b = pair
            answers[pair] = events[bisect_left(events, a):bisect_left(events, b)]


def _variable(source, book, answers):
    for start, end, group in _bands(answers, 0):
        if book is None:
            # Unary plus gives integer spelling even for Boolean fields.
            lines = [f"{+number},{+qty},{qty * price}\n" if not void else ""
                     for number, qty, price, void in source[start:end]]
            packed = "".join(lines).encode("ascii")
        else:
            lines = list(map(book.__getitem__, source[start:end]))
            packed = b"".join(lines)
        if len(group) == 1:
            answers[group[0]] = packed
            continue
        cuts = list(accumulate(map(len, lines), initial=0))
        for pair in group:
            answers[pair] = packed[cuts[pair[0] - start]:cuts[pair[1] - start]]


def competitor(payload):
    if len(payload) == 3:
        source, arg, windows = payload
        op = "expand"
    else:
        op, source, arg, windows = payload
    if not windows:
        return ()
    if op == "upper":
        # Avoid the sort and response map for a cheap built-in transformation.
        if len(source) <= 64 * len(windows):
            text = source.upper()
            return tuple(text[a:b] for a, b in windows)
        return tuple(source[a:b].upper() for a, b in windows)
    if op == "rises":
        if arg <= 0 or arg > 255:
            return ((),) * len(windows)
        answers = dict.fromkeys(windows, ())
        _crossings(source, arg, answers)
    else:
        answers = dict.fromkeys(windows, b"")
        if op == "rgb":
            _pixels(source, arg, answers)
        elif op in ("sales", "expand"):
            _variable(source, arg, answers)
        else:
            raise ValueError(op)
    return tuple(map(answers.__getitem__, windows))
