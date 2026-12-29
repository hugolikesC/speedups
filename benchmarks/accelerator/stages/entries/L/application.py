"""Print shelf labels for packs of craft card from fixed-width ticket records."""

from operator import add as _add


_SHADES = ("White", "Ivory", "Sand", "Rose", "Sky", "Mint", "Lilac", "Grey", "Navy", "Black")
_FINISHES = ("smooth", "ribbed", "linen", "pearl", "recycled",
             "embossed", "marbled", "matte", "gloss", "flecked")
_SIZES = ((74, 105), (105, 148), (148, 210), (210, 297), (297, 420),
          (100, 150), (120, 180), (150, 150), (200, 200), (300, 300))
_SHEETS = (1, 5, 10, 12, 20, 25, 50, 100, 200, 250)
_WIDTH = 20


def label():
    return "Craft card pack labels from print tickets"


def make(seed, n, k):
    if not n:
        return ()
    job = 1_000_000_000 + seed
    start = (seed - 1) * 1009
    return tuple(
        b"%04d/%010d/%04d" % ((start + 137 * (i % k)) % 10000, job, i + 1)
        for i in range(n)
    )


def prepare(item):
    """Extract the catalogue number, ignoring the job and line numbers."""
    return int(item[:4])


def finish(value):
    """Render the stock description and pack specification."""
    stock, pack = divmod(value, 100)
    shade, surface = divmod(stock, 10)
    size, quantity = divmod(pack, 10)
    width, height = _SIZES[size]
    count = _SHEETS[quantity]
    noun = "sheet" if count == 1 else "sheets"
    return (f"{_SHADES[shade]} {_FINISHES[surface]} card, "
            f"{width} x {height} mm, {count} {noun}")


def _pairs(records, offset, zero, length):
    """Decode two decimal columns together, with one byte per result."""
    tens = int.from_bytes(records[offset::_WIDTH], "little") - zero
    ones = int.from_bytes(records[offset + 1::_WIDTH], "little") - zero
    return (10 * tens + ones).to_bytes(length, "little")


def fast(items):
    if not items:
        return ()
    records = b"".join(items)
    zero = int.from_bytes(b"0" * len(items), "little")
    stocks = _pairs(records, 0, zero, len(items))
    packs = _pairs(records, 2, zero, len(items))
    stock_codes = dict.fromkeys(stocks)
    pack_codes = dict.fromkeys(packs)
    if len(stock_codes) == len(pack_codes) == 1:
        return (finish(100 * stocks[0] + packs[0]),) * len(items)

    # Even distinct catalogue numbers can share either piece of the label.
    names = [None] * 100
    for stock in stock_codes:
        shade, surface = divmod(stock, 10)
        names[stock] = f"{_SHADES[shade]} {_FINISHES[surface]} card, "
    specs = [None] * 100
    for pack in pack_codes:
        size, quantity = divmod(pack, 10)
        width, height = _SIZES[size]
        count = _SHEETS[quantity]
        noun = "sheet" if count == 1 else "sheets"
        specs[pack] = f"{width} x {height} mm, {count} {noun}"

    return tuple(map(_add, map(names.__getitem__, stocks), map(specs.__getitem__, packs)))
