"""Render category breadcrumbs for print-on-demand art listings."""

_SUBJECTS = ("Abstracts", "Cityscapes", "Landscapes", "Patterns")
_SURFACES = ("Matte", "Gloss", "Satin", "Lustre")


def label():
    return "Art print catalogue paths from listing numbers"


def make(seed, n, k):
    if not n:
        return ()
    # An odd step visits each 16-bit category once before cycling.
    start = seed * 10001
    offset = seed * 16833
    return tuple(
        (((start + i) & 0xFFFFFFFF) << 16) | ((offset + (i % k) * 40503) & 0xFFFF)
        for i in range(n)
    )


def prepare(item):
    """Remove the individual listing serial to get its category code."""
    return item & 0xFFFF


def finish(value):
    subject = _SUBJECTS[value >> 14]
    width = 10 + ((value >> 8) & 63)
    height = 10 + ((value >> 2) & 63)
    surface = _SURFACES[value & 3]
    return f"{subject} > {width} x {height} cm > {surface}"


def fast(items):
    if not items:
        return ()
    # The high and low bytes of the category control disjoint text.
    prefixes = [""] * 256
    suffixes = [""] * 256
    paths = {}
    result = []
    for item in items:
        code = item & 0xFFFF
        path = paths.get(code)
        if not path:
            high = code >> 8
            low = code & 255
            prefix = prefixes[high]
            if not prefix:
                prefix = prefixes[high] = f"{_SUBJECTS[high >> 6]} > {10 + (high & 63)} x "
            suffix = suffixes[low]
            if not suffix:
                suffix = suffixes[low] = f"{10 + (low >> 2)} cm > {_SURFACES[low & 3]}"
            path = paths[code] = prefix + suffix
        result.append(path)
    return tuple(result)
