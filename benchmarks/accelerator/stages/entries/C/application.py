"""Print imperial length labels for individual metric banner orders."""

from math import gcd


def label():
    return "Format banner lengths in feet and fractional inches"


def make(seed, n, k):
    if not n:
        return ()
    base = seed * 10000
    offset = seed * 37
    return tuple(
        b"%04dmm|order-%014d" % (500 + (offset + 197 * (i % k)) % 9000, base + i + 1)
        for i in range(n)
    )


def prepare(item):
    return int(item[:4])


def _inches(ticks):
    whole, part = divmod(ticks, 16)
    if not part:
        return f"{whole} in"
    divisor = gcd(part, 16)
    lead = f"{whole} " if whole else ""
    return f"{lead}{part // divisor}/{16 // divisor} in"


def finish(value):
    # One millimetre equals 80/127 sixteenths of an inch.
    feet, remainder = divmod((value * 80 + 63) // 127, 192)
    return f"{feet} ft {_inches(remainder)}"


def fast(items):
    if not items:
        return ()
    labels = {}
    # The four-digit field permits up to 9999 mm, or 32 whole feet.
    heads = [None] * 33
    tails = [None] * 192
    lines = []
    for item in items:
        field = item[:4]
        line = labels.get(field)
        if not line:
            feet, remainder = divmod((int(field) * 80 + 63) // 127, 192)
            head = heads[feet]
            if not head:
                heads[feet] = head = f"{feet} ft "
            tail = tails[remainder]
            if not tail:
                tails[remainder] = tail = _inches(remainder)
            labels[field] = line = head + tail
        lines.append(line)
    return tuple(lines)
