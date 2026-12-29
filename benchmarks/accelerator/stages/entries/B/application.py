"""Display millimetre cut-list records in feet and fractional inches."""

from math import gcd as _gcd


def label():
    return "Cut list labels in feet and sixteenths of an inch"


def make(seed, n, k):
    """One fixed-width millimetre field per individually numbered part."""
    order = []
    for i in range(n):
        mm = 1 + (1000 * seed + 256 * (i % k)) % 9999
        order.append(f"ORDER={seed} PART={i + 1} MM={mm:04d}")
    return tuple(order)


def prepare(item):
    return int(item[-4:])


def _inches(remainder):
    inches, fraction = divmod(remainder, 16)
    if not fraction:
        return f"{inches} in"
    divisor = _gcd(fraction, 16)
    whole = f"{inches} " if inches else ""
    return f"{whole}{fraction // divisor}/{16 // divisor} in"


def finish(value):
    # One millimetre is 80/127 sixteenths. Round before splitting into feet.
    ticks = (80 * value + 63) // 127
    feet, remainder = divmod(ticks, 192)
    inches = _inches(remainder)
    return f"{feet} ft {inches}" if feet else inches


def fast(items):
    """Cache exact fields and reuse both halves of the display independently."""
    if not items:
        return ()
    labels = {}
    # The largest four-digit amount rounds to less than 33 feet.
    prefixes = [None] * 33
    prefixes[0] = ""
    suffixes = [None] * 192
    output = []
    for item in items:
        field = item[-4:]
        text = labels.get(field)
        if text is None:
            ticks = (80 * int(field) + 63) // 127
            feet, remainder = divmod(ticks, 192)
            prefix = prefixes[feet]
            if prefix is None:
                prefixes[feet] = prefix = f"{feet} ft "
            suffix = suffixes[remainder]
            if suffix is None:
                suffixes[remainder] = suffix = _inches(remainder)
            labels[field] = text = prefix + suffix
        output.append(text)
    return tuple(output)
