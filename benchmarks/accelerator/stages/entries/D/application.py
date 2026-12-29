"""Display roll lengths from a whole-centimetre inventory feed."""

from math import gcd


def label():
    return "Roll length labels in centimetres and feet"


def make(seed, n, k):
    """Give each stock length distinct sub-centimetre remainders."""
    records = []
    for i in range(n):
        cycle, slot = divmod(i, k)
        cm = 1 + (29 * seed + 137 * slot) % 10000
        remainder = (seed // 10000 + 331 * seed + 53 * slot + 193 * cycle) % 10000
        records.append(cm * 10000 + remainder)
    return tuple(records)


def prepare(item):
    """Export whole centimetres as a decimal string from integer micrometres."""
    return str(item // 10000)


def _inches(eighths):
    whole, part = divmod(eighths, 8)
    if not part:
        return f"{whole} in"
    divisor = gcd(part, 8)
    fraction = f"{part // divisor}/{8 // divisor}"
    return f"{whole} {fraction} in" if whole else f"{fraction} in"


def finish(value):
    """Show the offered length alongside its imperial equivalent rounded down."""
    feet, rest = divmod(int(value) * 400 // 127, 96)
    return f"{value} cm / {feet} ft {_inches(rest)}"


def fast(items):
    """Share complete labels and the 96 possible inch readings within a foot."""
    if not items:
        return ()
    labels = {}
    inches = [None] * 96
    result = []
    for item in items:
        cm = item // 10000
        text = labels.get(cm)
        if text is None:
            feet, rest = divmod(cm * 400 // 127, 96)
            suffix = inches[rest]
            if suffix is None:
                suffix = inches[rest] = _inches(rest)
            text = labels[cm] = f"{cm} cm / {feet} ft {suffix}"
        result.append(text)
    return tuple(result)
