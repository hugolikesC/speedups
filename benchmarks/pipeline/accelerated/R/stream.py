"""A packing scanner sends one line receipt or a complete bay display."""
from itertools import chain, product
from json import JSONEncoder
from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter
from random import Random


_FIELDS = ("accepted", "fragile", "hold", "item", "line", "missing", "note",
           "order", "packed", "print-label", "required", "weight-g")
_WIDTH = 12
_BAYS = 16


def _layout(labels, first, last):
    # Each prefix closes the preceding pair and opens the next one.
    p = [("[[" if first else ",[") + _quote(labels[0]) + ","]
    p.extend("],[" + _quote(name) + "," for name in labels[1:])
    # In binary order, each header includes the first three decisions
    # and the opening of the item pair. The label decision has two forms.
    headers = tuple(f"{p[0]}{a}{p[1]}{f}{p[2]}{h}{p[3]}"
                    for a, f, h in product("01", repeat=3))
    printing = (p[9] + "0" + p[10], p[9] + "1" + p[10])
    return (headers, *p[4:9], printing, p[11], "]]\n" if last else "]")


def _render(layout, values):
    (accepted, fragile, hold, item, line, missing, note, order,
     packed, label, required, grams) = values
    headers, line_key, short_key, note_key, ref_key, qty_key, printing, mass_key, end = layout
    flags = 4 * accepted + 2 * fragile + hold
    item = "null" if item is None else _quote(item)
    missing = "null" if missing is None else _quote(missing)
    note = "null" if note is None else _quote(note)
    order = "null" if order is None else _quote(order)
    return (f"{headers[flags]}{item}{line_key}{line}{short_key}{missing}"
            f"{note_key}{note}{ref_key}{order}{qty_key}{packed}"
            f"{printing[label]}{required}{mass_key}{grams}{end}").encode("ascii")


class _Receipt:
    def __init__(self, names):
        self.layout = _layout(names, True, True)

    def encode(self, values):
        return _render(self.layout, values)


class _Display:
    """Compare groups of four bays, then reformat only the bays that changed."""

    def __init__(self, names):
        self.groups = []
        step = 4 * _WIDTH
        for start in range(0, len(names), step):
            bays = []
            for pos in range(start, min(start + step, len(names)), _WIDTH):
                stop = pos + _WIDTH
                layout = _layout(names[pos:stop], pos == 0, stop == len(names))
                bays.append((pos // _WIDTH, slice(pos - start, stop - start), layout))
            self.groups.append((slice(start, start + step), bays))
        self.previous = [()] * len(self.groups)
        self.parts = [b""] * (len(names) // _WIDTH)
        self.reply = b""

    def encode(self, values):
        changed = False
        for i, (span, bays) in enumerate(self.groups):
            current = values[span]
            old = self.previous[i]
            if current == old:
                continue
            changed = True
            self.previous[i] = current
            for index, cut, layout in bays:
                row = current[cut]
                if row != old[cut]:
                    self.parts[index] = _render(layout, row)
        if changed:
            self.reply = b"".join(self.parts)
        return self.reply


class _Reordered:
    """Fallback for label sets that interleave bays or change field order."""

    def __init__(self, names):
        self.select = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
        self.names = self.select(names)
        self.dump = JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode

    def encode(self, values):
        rows = list(zip(self.names, self.select(values)))
        return (self.dump(rows) + "\n").encode("ascii")


def writer_factory(names):
    if names != tuple(sorted(names)):
        return _Reordered(names)
    if len(names) == _WIDTH:
        return _Receipt(names)
    return _Display(names)


def _scan(rng, serial):
    sku = f"{rng.choice(('BX', 'KIT', 'PN'))}-{rng.randrange(100000):05d}"
    order = f"{rng.choice(('WH', 'RT', 'SO'))}-{serial:08d}"
    line = rng.randrange(1, 61)
    fragile = rng.randrange(2)
    required = rng.randrange(1, 13)
    event = rng.randrange(10)
    item = sku
    if event < 3:
        packed = 0
        if event == 0:
            item, note = None, "Bin empty — recount"
        elif event == 1:
            item, note = f"ALT-{rng.randrange(10000):04d}", 'Wrong item in "returns" tote'
        else:
            note = "Damaged carton\nInspect before packing"
    elif event < 5:
        required = max(2, required)
        packed = rng.randrange(1, required)
        note = f"Split pick\t{required - packed} outstanding"
    else:
        packed = required
        note = rng.choice((None, None, "", "Keep upright ↑", r"Route A\04", "Carton 📦",
                           'Use 12" sleeve', "100% recycled wrap", "Garder au sec", "箱を再利用"))
        if event == 5:
            note = "Weight variance — verify scale"
    held = int(event < 3 or event == 5)
    missing = sku if packed < required else None
    label = int(not held and packed == required)
    grams = packed * rng.randrange(8, 2200)
    return (int(packed > 0), fragile, held, item, line, missing, note,
            order, packed, label, required, grams)


def _advance(rng, row, serial, idle):
    _, fragile, held, item, line, missing, _, order, packed, printed, required, grams = row
    if order is None:
        return _scan(rng, serial)
    if printed:
        return idle if rng.randrange(3) == 0 else _scan(rng, serial)
    # Continue a split pick, find a missing item or release a hold.
    item = missing or item
    unit = grams // packed if packed else rng.randrange(8, 2200)
    if packed < required:
        packed = rng.randrange(packed + 1, required + 1)
    missing = item if packed < required else None
    note = "Hold cleared" if held else "Split pick"
    return (1, fragile, 0, item, line, missing, note, order, packed,
            int(packed == required), required, packed * unit)


def cases(seed: int):
    rng = Random(seed)
    receipts = [_scan(rng, i + 1) for i in range(168)]
    idle = (0, 0, 0, None, 0, None, None, None, 0, 0, 0, 0)
    bays = [_scan(rng, 1000 + i) if i % 4 else idle for i in range(_BAYS)]
    names = tuple(f"Bay {i + 1:02d} / {key}" for i in range(_BAYS) for key in _FIELDS)
    display = []
    for tick in range(144):
        if tick % 6:  # Heartbeats resend the complete current display.
            start = rng.randrange(_BAYS)
            for offset in range(4 if tick % 17 == 0 else 1):
                i = (start + offset) % _BAYS
                bays[i] = _advance(rng, bays[i], 2000 + tick * _BAYS + i, idle)
        display.append(tuple(chain.from_iterable(bays)))
    return {"packing-scans": (_FIELDS, receipts, writer_factory),
            "packing-bays": (names, display, writer_factory)}
