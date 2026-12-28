"""Tote demand and pick-station combinations for active delivery orders."""

from random import Random


CAPACITY = 12


def _stations(order):
    return (1 in order) | ((2 in order) << 1) | ((3 in order) << 2)


def _totes(units):
    return (units + CAPACITY - 1) // CAPACITY


def _edge(order):
    return len(order), _stations(order)


def scan(data):
    orders = data.split(b"\0")
    combinations = [0] * 8
    totes = 0
    for order in orders:
        if order:
            combinations[_stations(order)] += 1
            totes += _totes(len(order))
    return (len(orders) > 1, _edge(orders[0]), _edge(orders[-1]),
            len(data) - len(orders) + 1, totes, tuple(combinations))


def merge(a, b):
    sep_a, first_a, (na, ma), units_a, totes_a, counts_a = a
    sep_b, (nb, mb), last_b, units_b, totes_b, counts_b = b
    joint = na + nb, ma | mb
    counts = [x + y for x, y in zip(counts_a, counts_b)]
    totes = totes_a + totes_b
    if na and nb:
        # Replace two provisional orders by one, even if their masks match.
        counts[ma] -= 1
        counts[mb] -= 1
        counts[ma | mb] += 1
        totes += _totes(na + nb) - _totes(na) - _totes(nb)
    return (sep_a or sep_b, first_a if sep_a else joint,
            last_b if sep_b else joint, units_a + units_b, totes, tuple(counts))


class _Manifest:
    def __init__(self):
        self.orders = {}
        self.key_bytes = 0
        self.previous = None

    def apply(self, data):
        if data == self.previous:
            return self.answer
        parts = data.split(b"\0")
        orders = self.orders
        # Bound both stored key bytes and dictionary entries as orders leave.
        if self.key_bytes > 2 * len(data) or len(orders) > 2 * len(parts):
            orders.clear()
            self.key_bytes = 0
        lookup = orders.get
        counts = [0] * 8
        totes = 0
        for order in parts:
            if not order:
                continue
            info = lookup(order)
            if info is None:
                size = len(order)
                info = orders[order] = _stations(order), _totes(size)
                self.key_bytes += size
            mask, needed = info
            counts[mask] += 1
            totes += needed
        self.answer = (len(parts) > 1, _edge(parts[0]), _edge(parts[-1]),
                       len(data) - len(parts) + 1, totes, tuple(counts))
        self.previous = data
        return self.answer


def special():
    return _Manifest()


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def product():
        choice = draw(100)
        if choice < 10:
            return 1
        if choice < 17:
            return 2
        if choice < 22:
            return 3
        return 4 + draw(252)

    def basket():
        units = bytearray()
        for _ in range(6 + draw(9)):
            sku = product()
            units.append(sku)
            if draw(4) == 0:
                units.append(sku)
        return bytes(units)

    active = [basket() for _ in range(600 + draw(81))]
    snapshots = [b"", b"\0".join(active)]
    for poll in range(1, 33):
        if poll % 11:
            if poll % 8 == 0:
                del active[:60 + draw(21)]
            for _ in range(draw(4)):
                active.pop(draw(len(active)))
            for _ in range(2 + draw(6)):
                i = draw(len(active))
                order = active[i]
                if len(order) > 6 and draw(3) == 0:
                    active[i] = order[:-1]
                elif len(order) < 28:
                    active[i] = order + bytes((product(),))
            active.extend(basket() for _ in range(8 + draw(8)))
        snapshots.append(b"\0".join(active))
    return {"Active grocery deliveries and tote demand": tuple(snapshots)}
