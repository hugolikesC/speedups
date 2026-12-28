"""Rank physical pieces for a pottery studio's packing bench."""

from random import Random


# Cup, mug, bowl, plate, serving bowl, jug, vase and platter. Prices in cents.
_BASE = (2200, 3600, 4100, 4600, 5400, 7400, 9100, 11900)
_PICK = 8


def label():
    return "Pottery lot packing priority"


def k():
    return _PICK


def _proceeds(form, grade, read):
    if grade == 2:
        price = read(f"second_{form}")
        fee = read("market_bp")
        packing = read(f"wrap_{form}")
    elif read(f"accept_{form}"):
        price = read(f"gallery_{form}")
        fee = read("gallery_bp")
        packing = read(f"box_{form}")
    else:
        price = read(f"studio_{form}")
        fee = read("studio_bp")
        packing = read(f"wrap_{form}")
    commission = (price * fee + 5000) // 10000
    return max(0, price - commission - packing)


def score(item, read):
    grade = read(f"grade_{item}")
    if grade == 0:
        return -1
    return _proceeds(item // 8, grade, read)


def post(value):
    """Reserve zero for holds. Use five-dollar bands up to 75 dollars."""
    if value < 0:
        return 0
    return min(16, 1 + value // 500)


def _first_positions(bands):
    winners = []
    find = bands.find
    for band in range(16, -1, -1):
        pos = find(band)
        while pos >= 0:
            winners.append(pos)
            if len(winners) == _PICK:
                return tuple(winners)
            pos = find(band, pos + 1)
    return tuple(winners)


def special(payload):
    """Compose the inspection and pricing tables before mapping the queue."""
    initial, frames = payload
    lots = {f"grade_{i}": i for i in range(64)}
    rates = {}
    read = rates.__getitem__
    routes = bytearray(256)
    tiers = bytearray(256)
    answers = []
    for changes, items in frames:
        # Apply all writes before projecting a single price. The first
        # frame's replacements can override entries in the initial sheet.
        updates = changes if answers else initial + changes
        if updates:
            dirty = 0
            for field, value in updates:
                lot = lots.get(field)
                if lot is not None:
                    routes[lot] = 3 * (lot // 8) + value
                else:
                    rates[field] = value
                    if dirty != 255:
                        # Local rates end in a single form digit. The three
                        # commission rates apply across all eight forms.
                        dirty |= 255 if field.endswith("_bp") else 1 << int(field[-1])
            while dirty:
                form = dirty.bit_length() - 1
                dirty ^= 1 << form
                # Slot 3 * form is the permanent hold band.
                tiers[3 * form + 1] = post(_proceeds(form, 1, read))
                tiers[3 * form + 2] = post(_proceeds(form, 2, read))
            table = routes.translate(tiers)
        bands = bytes(items).translate(table)
        answers.append(_first_positions(bands))
    return tuple(answers)


def _sheet(rng):
    fields = [(f"grade_{i}", rng.choice((0, 1, 1, 1, 1, 1, 2, 2))) for i in range(64)]
    for form, base in enumerate(_BASE):
        price = base + rng.randrange(-300, 325, 25)
        fields.extend((
            (f"accept_{form}", rng.randrange(2)),
            (f"studio_{form}", price),
            (f"gallery_{form}", price * rng.randrange(119, 141) // 100),
            (f"second_{form}", price * rng.randrange(40, 66) // 100),
            (f"box_{form}", 230 + 50 * form + rng.randrange(80)),
            (f"wrap_{form}", 60 + 14 * form + rng.randrange(45)),
        ))
    fields.extend((
        ("gallery_bp", rng.randrange(3000, 4501, 100)),
        ("studio_bp", rng.randrange(200, 351, 5)),
        ("market_bp", rng.randrange(500, 1501, 50)),
    ))
    return tuple(fields)


def _studio(rng):
    initial = _sheet(rng)
    values = dict(initial)
    stock = list(range(64)) * 3
    rng.shuffle(stock)
    frames = []
    for turn in range(28):
        if turn:
            # Remove sold pieces and put short runs of new pieces at the end.
            target = min(216, max(160, len(stock) + rng.randrange(-3, 4)))
            sold = rng.sample(range(len(stock)), rng.randrange(5, 14))
            for pos in sorted(sold, reverse=True):
                stock.pop(pos)
            while len(stock) < target:
                size = min(target - len(stock), rng.randrange(1, 5))
                stock.extend([rng.randrange(64)] * size)

        changes = []
        if rng.randrange(5):
            # A lot is released, put on hold or regraded after inspection.
            field = f"grade_{rng.choice(stock)}"
            alternatives = ((1, 1, 1, 2), (0, 2), (0, 1, 1))
            changes.append((field, rng.choice(alternatives[values[field]])))
        if rng.randrange(3) == 0:
            field = f"accept_{rng.randrange(8)}"
            changes.append((field, 1 - values[field]))
        if rng.randrange(2) == 0:
            rate = rng.choice(("studio", "gallery", "second", "box", "wrap"))
            field = f"{rate}_{rng.randrange(8)}"
            changes.append((field, max(0, values[field] + rng.choice((-25, 25, 50)))))
        if rng.randrange(9) == 0:
            field = rng.choice(("gallery_bp", "studio_bp", "market_bp"))
            changes.append((field, max(0, values[field] + rng.choice((-25, 25)))))
        values.update(changes)
        frames.append((tuple(changes), tuple(stock)))
    return initial, tuple(frames)


def _guest_sellers(rng):
    # The same numbered trays and sales channels serve a succession of
    # guest sellers, each supplying a complete inventory and terms sheet.
    initial = _sheet(rng)
    frames = []
    for turn in range(28):
        changes = _sheet(rng) if turn else ()
        items = tuple(rng.randrange(64) for _ in range(rng.randrange(144, 241)))
        frames.append((changes, items))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _studio(rng), "adverse": _guest_sellers(rng)}
