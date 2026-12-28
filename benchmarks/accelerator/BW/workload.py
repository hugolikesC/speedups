"""Assign the next six express van spaces to cartons on a retail pick list."""

from random import Random


_SHOPS = 8
_GOODS = 6
_LINES = _SHOPS * _GOODS
_SPACES = 6


def label():
    return "Retail express carton allocation"


def k():
    return _SPACES


def _fields(item):
    shop, product = divmod(item, _GOODS)
    return f"days_{shop}", f"rate_{item}", f"factor_{product}", f"stock_{item}"


def score(item, read):
    """Share of demand left uncovered before the regular delivery, in basis points."""
    delay, sales, campaign, stock = _fields(item)
    days = read(delay)
    if not days:
        return 0
    rate = read(sales)
    if not rate:
        return 0
    demand = (days * rate * read(campaign) + 99) // 100
    if not demand:
        return 0
    missing = demand - read(stock)
    if missing <= 0:
        return 0
    return (10_000 * missing + demand - 1) // demand


def post(value):
    """Round the shortage up to one of four urgency bands, with zero for covered."""
    return (value + 2499) // 2500


def _winners(bands):
    selected = []
    for band in range(4, -1, -1):
        position = bands.find(band)
        while position >= 0:
            selected.append(position)
            if len(selected) == _SPACES:
                return tuple(selected)
            position = bands.find(band, position + 1)


def special(payload):
    initial, frames = payload
    values = dict(initial)
    fields = tuple(_fields(i) for i in range(_LINES))
    readers = {}
    for line, names in enumerate(fields):
        for name in names:
            readers.setdefault(name, []).append(line)

    levels = bytearray(256)
    dirty = set(range(_LINES))
    previous = ()
    replies = []
    for changes, items in frames:
        for name, replacement in changes:
            if values[name] != replacement:
                values[name] = replacement
                dirty.update(readers[name])

        rerank = items != previous
        if rerank:
            manifest = bytes(items)
            previous = items
        for line in dirty:
            days, rate, factor, stock = fields[line]
            demand = (values[days] * values[rate] * values[factor] + 99) // 100
            units = values[stock]
            # Exact fusion of the two upward roundings.
            level = 0 if units >= demand else 4 - (4 * units // demand)
            old = levels[line]
            if old == level:
                continue
            levels[line] = level
            if not rerank:
                # Test the best position this code could have before or
                # after the edit against the previous last winner.
                top = max(old, level)
                if top >= cutoff:
                    stop = last + 1 if top == cutoff else len(manifest)
                    rerank = manifest.find(line, 0, stop) >= 0
        dirty.clear()

        if rerank:
            bands = manifest.translate(levels)
            winners = _winners(bands)
            last = winners[-1]
            cutoff = bands[last]
        replies.append(winners)
    return tuple(replies)


def _pick_list(pick):
    # A scan position denotes one packed carton. Several cartons can be for
    # the same shop and product. One product may be absent at each shop.
    tickets = []
    for shop in range(_SHOPS):
        omitted = pick(_GOODS + 1)
        for product in range(_GOODS):
            if product != omitted:
                tickets.extend([shop * _GOODS + product] * (3 + pick(3)))
    for i in range(len(tickets) - 1, 0, -1):
        j = pick(i + 1)
        tickets[i], tickets[j] = tickets[j], tickets[i]
    return tickets


def _job(pick, busy):
    initial = [(f"days_{s}", 2 + pick(3)) for s in range(_SHOPS)]
    initial.extend((f"factor_{p}", 80 + 10 * pick(6)) for p in range(_GOODS))
    for line in range(_LINES):
        initial.append((f"rate_{line}", 2 + pick(15)))
        initial.append((f"stock_{line}", pick(65)))

    frames = []
    for step in range(32):
        stage = step % 8
        if busy or stage == 0:
            tickets = _pick_list(pick)
        changes = []
        if busy:
            # Each new dispatch reconciles fresh forecasts and store counts.
            changes.extend((f"days_{s}", pick(4)) for s in range(_SHOPS))
            changes.extend((f"factor_{p}", 60 + 10 * pick(15)) for p in range(_GOODS))
            for line in range(_LINES):
                if pick(4):
                    changes.append((f"stock_{line}", 6 + pick(85)))
                if pick(4) == 0:
                    changes.append((f"rate_{line}", pick(19)))
        elif stage != 7:
            # A small stocktake between previews of the same dispatch.
            lines = list(range(_LINES))
            for _ in range(1 + pick(3)):
                line = lines.pop(pick(len(lines)))
                if pick(5):
                    changes.append((f"stock_{line}", pick(65)))
                else:
                    changes.append((f"rate_{line}", pick(19)))
            if stage == 0:
                changes.append((f"days_{pick(_SHOPS)}", pick(6)))
            if stage == 4:
                changes.append((f"factor_{pick(_GOODS)}", 70 + 10 * pick(11)))
        frames.append((tuple(changes), tuple(tickets)))
    return tuple(initial), tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _job(pick, False), "adverse": _job(pick, True)}
