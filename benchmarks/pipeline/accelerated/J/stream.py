"""Quoted carton costs for a buyer's line card and replenishment sheet."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


_FIELDS = ("currency", "discount_cents", "freight_cents", "line_cents",
           "pack_cents", "pack_count", "pack_units", "subtotal_cents")


def _pieces(names, first, last):
    # Quote labels once, including any characters significant to JSON.
    a, b, c, d, e, f, g, h = map(encode_basestring_ascii, names)
    return (("[[" if first else ",[") + a + ',"', '"],[' + b + ",",
            "],[" + c + ",", "],[" + d + ",", "],[" + e + ",",
            "],[" + f + ",", "],[" + g + ",", "],[" + h + ",",
            "]]\n" if last else "]")


def _line(parts, values):
    # Currency is exactly three uppercase ASCII letters. The five monetary
    # fields can independently be absent. Count and units are integers.
    a, b, c, d, e, f, g, h, end = parts
    code, discount, freight, total, price, count, units, subtotal = values
    if discount is None:
        discount = "null"
    if freight is None:
        freight = "null"
    if total is None:
        total = "null"
    if price is None:
        price = "null"
    if subtotal is None:
        subtotal = "null"
    return (f"{a}{code}{b}{discount}{c}{freight}{d}{total}{e}{price}"
            f"{f}{count}{g}{units}{h}{subtotal}{end}").encode("ascii")


class _Card:
    def __init__(self, names):
        self.parts = _pieces(names, True, True)

    def encode(self, values):
        return _line(self.parts, values)


class _Section:
    __slots__ = ("span", "previous", "lines")

    def __init__(self, names, start):
        self.span = slice(start, start + 32)
        self.previous = None
        self.lines = []
        for i in range(start, min(start + 32, len(names)), 8):
            cut = slice(i, i + 8)
            pieces = _pieces(names[cut], i == 0, i + 8 == len(names))
            self.lines.append((i // 8, cut, pieces))


class _Sheet:
    def __init__(self, names):
        self.sections = [_Section(names, i) for i in range(0, len(names), 32)]
        self.rows = [None] * (len(names) // 8)
        self.encoded = [None] * len(self.rows)
        self.reply = None

    def encode(self, values):
        # Every section starts with no previous tuple. The first call fills
        # all row fragments. Later calls compare at most four rows per change.
        rows, encoded = self.rows, self.encoded
        changed = False
        for section in self.sections:
            block = values[section.span]
            if block != section.previous:
                changed = True
                for index, cut, pieces in section.lines:
                    row = values[cut]
                    if row != rows[index]:
                        encoded[index] = _line(pieces, row)
                        rows[index] = row
                section.previous = block
        if changed:
            self.reply = b"".join(encoded)
        return self.reply


class _Ordered:
    def __init__(self, names, ordered, writer):
        indices = {label: i for i, label in enumerate(names)}
        self.reorder = itemgetter(*(indices[label] for label in ordered))
        self.writer = writer

    def encode(self, values):
        return self.writer.encode(self.reorder(values))


def _writer(names):
    ordered = tuple(sorted(names))
    writer = _Card(ordered) if len(names) == 8 else _Sheet(ordered)
    return writer if ordered == names else _Ordered(names, ordered, writer)


def _draws(seed):
    # Derive inclusive bounded draws from the stable Random.random sequence.
    unit = Random(seed).random
    span = 1 << 53

    def draw(low, high):
        width = high - low + 1
        ceiling = span - span % width
        while True:
            x = int(unit() * span)
            if x < ceiling:
                return low + x % width

    return draw


def _cost(code, price, count, units, rebate_bp, charge):
    if count == 0:
        return code, None, 0, 0, price, 0, units, 0
    if price is None:
        return code, None, None, None, None, count, units, None
    subtotal = price * count
    discount = None
    if count >= 10 and rebate_bp:
        discount = (subtotal * rebate_bp + 5000) // 10_000
    net = subtotal - (discount or 0)
    freight = 0 if net >= 40_000 else charge
    total = None if freight is None else net + freight
    return code, discount, freight, total, price, count, units, subtotal


def _bids(draw):
    frames = []
    # Sixty scanned products. Each supplier quotes in its own currency
    # and may offer a different number of units per carton.
    for _ in range(60):
        wanted = draw(15, 260)
        nominal = draw(60, 475)
        for code, factor, rebate in (("USD", 100, 250), ("CAD", 135, 400), ("EUR", 92, 500)):
            units = (4, 6, 10, 12, 20, 24)[draw(0, 5)]
            count = (wanted + units - 1) // units
            price = nominal * units * (factor + draw(-8, 8)) // 100
            charge = None if draw(1, 6) == 1 else draw(600, 2200)
            if draw(1, 12) == 1:
                price = None
            frames.append(_cost(code, price, count, units, rebate, charge))
    return _FIELDS, frames, _writer


def _replenishment(draw):
    names = tuple(f"sku-{i:03d}/{field}" for i in range(1, 33) for field in _FIELDS)
    items, frames = [], []
    for _ in range(32):
        code = ("USD", "CAD", "EUR")[draw(0, 2)]
        units = (4, 6, 10, 12, 20, 24)[draw(0, 5)]
        items.append([code, units * draw(80, 350), draw(1, 18), units,
                      draw(1, 8) * 50, draw(500, 1600)])

    def snapshot():
        # Recompute all costs. Only the complete value tuple reaches the writer.
        frames.append(tuple(v for item in items for v in _cost(*item)))

    for shift in range(14):
        if shift:
            # Recount one aisle at opening and all aisles at mid-cycle.
            start = 4 * (shift % 8)
            for item in (items if shift == 7 else items[start:start + 4]):
                item[2] = draw(1, 18)
        snapshot()
        items[draw(0, 31)][2] += draw(1, 4)
        snapshot()
        revised = items[draw(0, 31)]
        revised[1] = max(1, revised[1] + draw(-15, 45))
        snapshot()

        # A vendor withdraws a quote, confirms a new price and then freight.
        pending = items[draw(0, 31)]
        price, charge = pending[1], pending[5]
        pending[1] = None
        snapshot()
        pending[1], pending[5] = max(1, price + draw(-10, 30)), None
        snapshot()
        pending[5] = charge
        snapshot()
        items[draw(0, 31)][2] = 0
        snapshot()
        snapshot()  # Read-only sign-off.
    return names, frames, _writer


def cases(seed: int) -> dict[str, tuple]:
    return {
        "j-supplier-bids": _bids(_draws(2 * seed)),
        "j-replenishment": _replenishment(_draws(2 * seed + 1)),
    }
