"""Exact range predicates for stable, equal-geometry inputs."""


def _check(n, width, size):
    if type(width) is not int or width <= 0:
        raise ValueError("block width must be a positive integer")
    if type(n) is not int or n != (size + width - 1) // width:
        raise ValueError("plan and input have different block counts")


def changed(n, width, before, after):
    """Return a byte comparison probe. Treat unequal sizes as changed first."""
    if type(before) is not bytes or type(after) is not bytes:
        raise TypeError("expected two byte strings")
    if len(before) != len(after):
        raise ValueError("compare lengths before checking page contents")
    _check(n, width, len(before))
    other = memoryview(after)

    def differs(lo, hi):
        start = lo * width
        return not before.startswith(other[start:hi * width], start)

    return differs


def below(n, width, values, threshold=0):
    """Return a probe for a list or tuple of totally ordered numbers."""
    _check(n, width, len(values))

    def low(lo, hi):
        return min(values[lo * width:hi * width]) < threshold

    return low
