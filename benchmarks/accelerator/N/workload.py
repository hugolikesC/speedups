"""Allocation of sealed retail cartons across eight delivery stops."""

from random import Random


def label():
    return "Eight-store carton allocation"


def post(value):
    """Number of six-unit cartons required for the covered shortage."""
    return (value + 5) // 6 if value > 0 else 0


def score(item, read):
    """Units of this store's shortage covered after higher priorities."""
    product, stop = divmod(item, 8)
    prefix = f"need_{product}_"
    need = read(prefix + str(stop))
    if need <= 0:
        return 0
    left = read(f"stock_{product}")
    if left <= 0:
        return 0
    upper = 6 * ((need + 5) // 6)
    lower = upper - 6
    first = None
    for other, digit in enumerate("01234567"):
        if other == stop:
            continue
        units = read(prefix + digit)
        if units <= lower:
            continue
        if units <= upper:
            if first is None:
                first = read(f"first_{product}")
            if (other - first) % 8 > (stop - first) % 8:
                continue
        left -= (units + 5) // 6
        if left <= 0:
            return 0
    return min(need, 6 * left)


def _project(column, value):
    if column < 8:
        return post(value)
    if column == 8:
        return max(0, value)
    return value % 8


def _plan(row, route):
    """Return all eight shipments and the final funded stop, if scarce."""
    left, first = row[8], row[9]
    if not left:
        return (0,) * 8, None
    wants = row[:8]
    if left >= sum(wants):
        return wants, None
    shipments = [0] * 8
    order = sorted(route[first:first + 8], key=wants.__getitem__, reverse=True)
    for stop in order:
        if wants[stop] >= left:
            shipments[stop] = left
            return shipments, stop
        shipments[stop] = wants[stop]
        left -= wants[stop]


def special(payload):
    """Project quantities once, then maintain one allocation per product."""
    initial, frames = payload
    # Each product row holds eight carton requests, stock and route origin.
    groups, columns = {}, {}
    for name, value in initial:
        kind, product, *slot = name.split("_")
        base = int(product) * 8
        col = int(slot[0]) if kind == "need" else 8 if kind == "stock" else 9
        if base not in groups:
            groups[base] = [0] * 10
        row = groups[base]
        row[col] = _project(col, value)
        columns[name] = base, row, col

    route = tuple(range(8)) * 2
    dirty = groups.copy()
    issued, cuts = {}, {}
    lookup = issued.__getitem__
    replies = []
    for changes, items in frames:
        for name, raw in changes:
            base, row, col = columns[name]
            new = _project(col, raw)
            old = row[col]
            if old == new:
                continue
            row[col] = new
            if base in dirty:
                continue
            cut = cuts[base]
            if col < 8:
                if not row[8]:
                    continue
                if cut is not None and not issued[base + col]:
                    # A losing stop still behind the funded prefix cannot
                    # change any shipment, even if its carton request grew.
                    last, first = row[cut], row[9]
                    if new < last or (new == last and
                                      (col - first) % 8 > (cut - first) % 8):
                        continue
            elif col == 8 and cut is not None:
                # The same last stop can absorb the entire stock adjustment.
                amount = issued[base + cut] + new - old
                if 0 < amount <= row[cut]:
                    issued[base + cut] = amount
                    continue
            elif col == 9 and cut is None:
                continue
            dirty[base] = row

        for base, row in dirty.items():
            amounts, cuts[base] = _plan(row, route)
            for item, amount in enumerate(amounts, base):
                issued[item] = amount
        dirty.clear()
        replies.append(tuple(map(lookup, items)))
    return tuple(replies)


def _history(rng, turnover):
    products = rng.sample(range(10, 300), 12)
    fields = {}
    for p in products:
        fields[f"stock_{p}"] = rng.randint(1, 10)
        fields[f"first_{p}"] = rng.randrange(8)
        for s in range(8):
            fields[f"need_{p}_{s}"] = rng.randint(-3, 18)
    initial = tuple(fields.items())
    slots = tuple(8 * p + s for p in products for s in range(8))
    frames = []
    for t in range(36):
        delta = {}
        if t and turnover:
            # Reconcile every product for the next distribution wave.
            for p in products:
                delta[f"stock_{p}"] = rng.randint(0, 14)
                delta[f"first_{p}"] = (fields[f"first_{p}"] + 1) % 8
                for s in range(8):
                    delta[f"need_{p}_{s}"] = rng.randint(-4, 22)
            rng.shuffle(products)
        elif t and t % 11:
            # Shelf counts, occasional receipt of a carton and route rotation.
            for item in rng.sample(slots, rng.randint(2, 5)):
                p, s = divmod(item, 8)
                key = f"need_{p}_{s}"
                delta[key] = fields[key] + rng.choice((-6, -2, -1, 1, 2, 6))
            if t % 3 == 0:
                key = f"stock_{rng.choice(products)}"
                delta[key] = max(0, fields[key] + rng.choice((-1, 1, 2)))
            if t % 7 == 0:
                key = f"first_{rng.choice(products)}"
                delta[key] = (fields[key] + 1) % 8
        fields.update(delta)
        # The dispatch sheet and extra scanner lookups share the same plan.
        sheet = tuple(8 * p + s for s in range(8) for p in products)
        lookups = tuple(rng.choices(slots, k=rng.randint(8, 24)))
        frames.append((tuple(delta.items()), sheet + lookups))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _history(rng, False), "adverse": _history(rng, True)}
