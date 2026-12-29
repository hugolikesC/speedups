"""Find the horizontal print position of each fixed-pitch product title."""

_HEADER = 15  # U, a thirteen-digit unit serial and a space
_LINE_DOTS = 480
_CELL_DOTS = 12

_COLORS = ("Red", "Blue", "White", "Yellow", "Black", "Silver", "Pink", "Grey")
_KINDS = ("vinyl", "paper", "cloth", "foil", "masking", "gaffer", "duct", "reflective")
_WIDTHS = (6, 9, 10, 12, 15, 16, 18, 20, 22, 24, 25, 30, 36, 40, 48, 60)
_LENGTHS = (5, 10, 15, 20, 25, 30, 40, 50)


def label():
    return "Center tape roll titles on printed labels"


def _title(slot):
    slot, color = divmod(slot, len(_COLORS))
    slot, kind = divmod(slot, len(_KINDS))
    length, width = divmod(slot, len(_WIDTHS))
    return f"{_COLORS[color]} {_KINDS[kind]} tape {_WIDTHS[width]}mm x {_LENGTHS[length]}m"


def make(seed, n, k):
    if not n:
        return ()
    # An odd step visits each of the 8192 catalog entries exactly once.
    titles = tuple(_title((seed + 1013 * j) % 8192) for j in range(k))
    first = (seed - 1) * 8192
    return tuple(f"U{first + i:013d} {titles[i % k]}" for i in range(n))


def prepare(item):
    """Extract the ASCII bytes for the printer's title line."""
    return item[_HEADER:].encode("ascii")


def finish(value):
    """Center the title and return its left edge in printer dots."""
    return (_LINE_DOTS - _CELL_DOTS * len(value)) // 2


def fast(items):
    """Index the layout by the complete record length."""
    if not items:
        return ()
    step = _CELL_DOTS // 2
    origin = _LINE_DOTS // 2 + _HEADER * step
    positions = tuple(range(origin, -1, -step))
    return tuple(map(positions.__getitem__, map(len, items)))
