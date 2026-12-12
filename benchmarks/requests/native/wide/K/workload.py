"""Supplier comparison for a catalogue of independently quoted order lines."""
from operator import itemgetter
from random import Random


_PRODUCTS = 1536
_SELLERS = 48
# Ten inputs per product, then six per seller, then the selected depot.
_TERMS = 10 * _PRODUCTS
_DEPOT = _TERMS + 6 * _SELLERS
# Three blocks of seller answers precede the ten answers per product.
_DAYS = _SELLERS
_RATE = 2 * _SELLERS
_LINES = 3 * _SELLERS


def _compute(q, read, ask):
    if q < _LINES:
        field, seller = divmod(q, _SELLERS)
        pos = _TERMS + 6 * seller
        if field == 0:
            if read(pos) == "paused":
                return None
            return read(pos + 2 + 2 * read(_DEPOT))
        if ask(seller) is None:
            return None
        if field == 1:
            return read(pos + 3 + 2 * read(_DEPOT))
        return 10000 - read(pos + 1)

    field = (q - _LINES) % 10
    start = q - field
    base = start - _LINES
    if field < 3:
        pos = base + 1 + 3 * field
        price = read(pos + 1)
        if price is None:
            return None
        qty = read(base)
        if read(pos + 2) < qty:
            return None
        seller = read(pos)
        rate = ask(_RATE + seller)
        if rate is None:
            return None
        return (qty * price * rate + 5000) // 10000 + ask(seller)
    if field == 3:
        winner = best = None
        for slot in range(3):
            cost = ask(start + slot)
            if cost is None:
                continue
            if best is None or cost < best:
                winner, best = slot, cost
            elif cost == best:  # transit matters only at a price tie
                challenger = read(base + 1 + 3 * slot)
                incumbent = read(base + 1 + 3 * winner)
                if ask(_DAYS + challenger) < ask(_DAYS + incumbent):
                    winner = slot
        return winner
    if field == 6:
        seller = ask(start + 4)
        return None if seller is None else ask(_DAYS + seller)

    slot = ask(start + 3)
    if slot is None:
        return "unavailable" if field == 9 else None
    if field == 4:
        return read(base + 1 + 3 * slot)
    if field == 5:
        return ask(start + slot)
    if field == 7:
        return read(base + 3 + 3 * slot) - read(base)
    if field == 8:
        alternate = None
        for i in range(3):
            if i != slot:
                cost = ask(start + i)
                if cost is not None and (alternate is None or cost < alternate):
                    alternate = cost
        return None if alternate is None else alternate - ask(start + 5)
    if ask(start + 8) is None:
        return "single offer"
    return "low stock" if ask(start + 7) < read(base) else "ready"


class _Catalogue:
    """Cache whole quote rows and track revisions of shared delivery terms."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.answers = [None] * count
        self.revision = 1
        self.checked = [0] * _PRODUCTS
        self.changed = [1] * _SELLERS
        for seller in range(_SELLERS):
            self._terms(seller)

    def _terms(self, seller):
        d, a = self.data, self.answers
        i = _TERMS + 6 * seller
        route = i + 2 + 2 * d[_DEPOT]
        freight = d[route] if d[i] == "open" else None
        if freight is None:
            days = rate = None
        else:
            days, rate = d[route + 1], 10000 - d[i + 1]
        if a[seller] == freight and a[_DAYS + seller] == days and a[_RATE + seller] == rate:
            return False
        a[seller], a[_DAYS + seller], a[_RATE + seller] = freight, days, rate
        return True

    def _update(self, edits):
        d, checked = self.data, self.checked
        touched = set()
        for i, v in edits.items():
            if d[i] == v:
                continue
            d[i] = v
            if i < _TERMS:
                checked[i // 10] = 0
            elif i == _DEPOT:
                touched.update(range(_SELLERS))
            else:
                touched.add((i - _TERMS) // 6)
        if touched:
            revision = self.revision + 1
            for seller in touched:
                if self._terms(seller):
                    self.changed[seller] = revision
                    self.revision = revision

    def _quote(self, base):
        d, a = self.data, self.answers
        start = _LINES + base
        qty = d[base]
        winner = source = best = days = left = backup = None
        for slot in range(3):
            pos = base + 1 + 3 * slot
            seller, price, stock = d[pos], d[pos + 1], d[pos + 2]
            rate = a[_RATE + seller]
            if price is None or stock < qty or rate is None:
                a[start + slot] = None
                continue
            cost = (qty * price * rate + 5000) // 10000 + a[seller]
            a[start + slot] = cost
            delay = a[_DAYS + seller]
            if best is None or cost < best or (cost == best and delay < days):
                backup, best = best, cost
                winner, source, days, left = slot, seller, delay, stock - qty
            elif backup is None or cost < backup:
                backup = cost
        gap = None if backup is None else backup - best
        if winner is None:
            flag = "unavailable"
        elif backup is None:
            flag = "single offer"
        else:
            flag = "low stock" if left < qty else "ready"
        a[start + 3:start + 10] = winner, source, best, days, left, gap, flag

    def apply(self, edits, requests):
        if edits:
            self._update(edits)
        if not requests:
            return ()
        rev, checked, changed = self.revision, self.checked, self.changed
        d = self.data
        for q in requests:
            if q < _LINES:
                continue
            product = (q - _LINES) // 10
            old = checked[product]
            if old != rev:
                base = 10 * product
                # Even an offer that lost last time can become the cheapest.
                if (not old or changed[d[base + 1]] > old or changed[d[base + 4]] > old
                        or changed[d[base + 7]] > old):
                    self._quote(base)
                checked[product] = rev
        if len(requests) == 1:
            return (self.answers[requests[0]],)
        return itemgetter(*requests)(self.answers)


def special(initial, count, compute):
    """Return a planner for this catalogue schema and the supplied initial state."""
    return _Catalogue(initial, count)


def _initial(rng):
    values = []
    for _ in range(_PRODUCTS):
        values.append(rng.randrange(1, 31))
        usual = rng.randrange(100, 8001)
        for seller in rng.sample(range(_SELLERS), 3):
            price = usual * rng.randrange(90, 111) // 100 if rng.randrange(25) else None
            values.extend((seller, price, rng.randrange(51)))
    for _ in range(_SELLERS):
        values.extend(("open", rng.randrange(1501)))
        for _ in range(2):
            freight = rng.randrange(0, 951) if rng.randrange(10) else None
            values.extend((freight, rng.randrange(1, 9)))
    values.append(0)
    return tuple(values)


def _pages(rng):
    # Browse every category, compare selected offers, then revisit a mixed shortlist.
    categories = list(range(_PRODUCTS // 32))
    rng.shuffle(categories)
    watch = []
    for category in categories:
        rows = range(32 * category, 32 * category + 32)
        yield rows, (4, 5, 6, 9)
        chosen = rng.sample(rows, 16)
        watch.extend(chosen[:8])
        yield chosen, (0, 1, 2, 3, 5, 7, 8, 9)
    rng.shuffle(watch)
    for i in range(0, len(watch), 16):
        yield watch[i:i + 16], (4, 5, 6, 7, 8, 9)


def _refresh(data, rows, tick, rng):
    patch = {}
    if tick % 15 == 7:  # one vendor revises its catalogue
        vendor = data[10 * rows[0] + 1]
        adjustment = rng.choice((96, 98, 103, 105))
        for base in range(0, _TERMS, 10):
            for pos in (base + 1, base + 4, base + 7):
                if data[pos] == vendor:
                    if data[pos + 1] is not None:
                        patch[pos + 1] = data[pos + 1] * adjustment // 100
                    patch[pos + 2] = rng.randrange(51)
        patch[_TERMS + 6 * vendor + 1] = rng.randrange(1501)
    if tick % 10 == 3:
        seller = data[10 * rows[-1] + 4]
        pos = _TERMS + 6 * seller
        patch[pos] = "paused" if data[pos] == "open" else "open"
    for product in rng.sample(rows, rng.randrange(1, 5)):
        base = 10 * product
        pos = base + 1 + 3 * rng.randrange(3)
        action = rng.randrange(6)
        if action < 3:
            patch[pos + 2] = rng.randrange(51)
        elif action == 3:
            patch[base] = rng.randrange(1, 31)
        else:
            price = data[pos + 1]
            if price is None:
                price = rng.randrange(100, 8001)
            patch[pos + 1] = max(1, price + rng.randrange(-80, 81))
    if tick % 12 == 10:  # a buyer replaces one of the listed suppliers
        base = 10 * rows[0]
        sellers = data[base + 1:base + 10:3]
        pos = base + 1 + 3 * rng.randrange(3)
        patch[pos] = rng.choice([s for s in range(_SELLERS) if s not in sellers])
        price = data[pos + 1]
        patch[pos + 1] = rng.randrange(100, 8001) if price is None else price * 97 // 100
        patch[pos + 2] = rng.randrange(51)
    return patch


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)
    initial = _initial(rng)
    data, frames = list(initial), []
    for tick, (rows, fields) in enumerate(_pages(rng)):
        if tick in (40, 80):
            # The buyer switches depot while a complete inventory feed arrives.
            stock = {i + j: rng.randrange(51)
                     for i in range(0, _TERMS, 10) for j in (3, 6, 9)}
            stock[_DEPOT] = 1 - data[_DEPOT]
            for i, v in stock.items():
                data[i] = v
            frames.append((stock, ()))
        edits = _refresh(data, rows, tick, rng) if tick else {}
        for i, v in edits.items():
            data[i] = v
        page = tuple(_LINES + 10 * p + k for p in rows for k in fields)
        # A pinned line repeats its total and shows its first supplier's terms.
        pinned = 10 * rows[0]
        seller = data[pinned + 1]
        requests = (*page, _LINES + pinned + 5, seller, _DAYS + seller)
        frames.append((edits, requests))
    return {"supplier-quotes": (initial, _LINES + _TERMS, _compute, frames)}
