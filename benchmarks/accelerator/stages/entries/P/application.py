"""Render two-row shelf labels for cartons of ribbon."""

from math import gcd


_FABRICS = (b"satin", b"cotton", b"velvet", b"twill", b"organza",
            b"linen", b"lace", b"grosgrain", b"nylon", b"jacquard")
_COLOURS = (b"White", b"Black", b"Red", b"Blue", b"Green",
            b"Ivory", b"Gold", b"Silver", b"Plum", b"Rust")
_WIDTHS = (3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 19, 25, 32, 38, 50, 75)
_LENGTHS = (5, 10, 15, 20, 25, 30, 50, 100)
_COUNTS = (1, 2, 3, 4, 6, 8, 10, 12)


def label():
    return "Ribbon carton labels with metric and fractional inch widths"


def make(seed, n, k):
    """Combine a product number and a distinct six-digit carton serial."""
    first, offset = divmod(seed, 102_400)
    items = []
    for i in range(n):
        slot = (1009 * offset + 7919 * (i % k)) % 102_400
        style, sizes = divmod(slot, 1024)
        width, pack = divmod(sizes, 64)
        length, count = divmod(pack, 8)
        spec = style * 100 + _WIDTHS[width]
        bundle = 100 * _LENGTHS[length] + _COUNTS[count]
        sku = spec * 100_000 + bundle
        items.append(sku * 1_000_000 + first + i + 1)
    return tuple(items)


def prepare(item):
    """Read the nine-digit product code independently of the carton serial."""
    return b"%09d" % (item // 1_000_000)


def _heading(fabric, colour):
    return (_COLOURS[colour] + b" " + _FABRICS[fabric] + b" ribbon").ljust(31)


def _size(width):
    # One millimetre is exactly 80/127 sixteenths of an inch.
    whole, part = divmod((80 * width + 63) // 127, 16)
    if part:
        divisor = gcd(part, 16)
        inches = b"%d/%d" % (part // divisor, 16 // divisor)
        if whole:
            inches = b"%d " % whole + inches
    else:
        inches = b"%d" % whole
    return (b"%d mm ~ %s in" % (width, inches)).ljust(20)


def _amount(length, count):
    return (b"%d x %d m = %d m" % (count, length, count * length)).rjust(20)


def finish(value):
    """Return two consecutive 40-column rows as printable ASCII."""
    title = _heading(value[0] - 48, value[1] - 48)
    size = _size(int(value[2:4]))
    amount = _amount(int(value[4:7]), int(value[7:9]))
    return b"".join((title, value, size, amount))


def fast(items):
    """Share the independently printable fields as well as complete labels."""
    titles = [None] * 100
    sizes = [None] * 100
    packs = {}
    labels = {}
    result = []
    for item in items:
        sku = item // 1_000_000
        card = labels.get(sku)
        if card is None:
            spec, pack = divmod(sku, 100_000)
            style, width = divmod(spec, 100)
            title = titles[style]
            if title is None:
                title = titles[style] = _heading(*divmod(style, 10)) + b"%02d" % style
            size = sizes[width]
            if size is None:
                size = sizes[width] = (b"%02d" % width, _size(width))
            amount = packs.get(pack)
            if amount is None:
                amount = packs[pack] = (b"%05d" % pack, _amount(*divmod(pack, 100)))
            card = labels[sku] = b"".join((title, size[0], amount[0], size[1], amount[1]))
        result.append(card)
    return tuple(result)
