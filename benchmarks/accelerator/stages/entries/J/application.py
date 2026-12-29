"""Print the product description for each individually tracked label roll."""

_STOCK = ("white paper", "kraft paper", "clear film", "silver film")
_GLUE = ("permanent", "removable", "low tack", "high tack")


def label():
    return "Product names for individually tracked label rolls"


def make(seed, n, k):
    if not n:
        return ()
    batch, first = divmod(seed - 1, 65536)
    serial = batch * 8192
    # The odd increment traverses the entire 16-bit catalogue before repeating.
    return tuple(((serial + i) << 16) | ((first + 997 * (i % k)) & 65535)
                 for i in range(n))


def prepare(item):
    """Keep the catalogue number and drop the physical roll serial."""
    return item & 65535


def finish(value):
    """Render a catalogue number as the name line of a packing label."""
    width = 25 + 5 * (value >> 12)
    height = 15 + 5 * ((value >> 8) & 15)
    stock = _STOCK[(value >> 6) & 3]
    glue = _GLUE[(value >> 4) & 3]
    count = 100 * ((value & 15) + 1)
    return f"{width} x {height} mm {stock}, {glue}, {count} labels per roll"


def fast(items):
    if not items:
        return ()
    names = {}
    sizes = [None] * 256
    variants = [None] * 256
    lines = []
    for item in items:
        code = item & 65535
        name = names.get(code)
        if name is None:
            size = code >> 8
            variant = code & 255
            left = sizes[size]
            if left is None:
                width = 25 + 5 * (size >> 4)
                height = 15 + 5 * (size & 15)
                left = sizes[size] = f"{width} x {height} mm "
            right = variants[variant]
            if right is None:
                stock = _STOCK[variant >> 6]
                glue = _GLUE[(variant >> 4) & 3]
                count = 100 * ((variant & 15) + 1)
                right = variants[variant] = f"{stock}, {glue}, {count} labels per roll"
            name = names[code] = left + right
        lines.append(name)
    return tuple(lines)
