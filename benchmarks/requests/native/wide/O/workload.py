"""Independent availability quotes for overlapping assembly kits."""

from bisect import bisect_left
from operator import itemgetter
from random import Random


# Each kit has 20 parts and shares five with its neighbour on either side.
_KITS = 48
_PARTS = 15 * (_KITS - 1) + 20
_KIT = 21 * _PARTS
# Six delivery windows for stock on hand, then six for confirmed receipts.
_HOURS = (0, 2, 4, 8, 12, 24, 30, 36, 42, 48, 60, 72, None)


def _compute(q, read, ask):
    if q >= _KIT:
        kit, option = divmod(q - _KIT, 3)
        first = 21 * 15 * kit + 18 + option
        ready = 0
        for part in range(first, first + 21 * 20, 21):
            when = ask(part)
            if when is None:
                return None
            ready = max(ready, when)
        return ready

    field = q % 21
    base = q - field
    if field < 6:
        stock = read(q)
        return None if stock is None else stock - read(q + 6)
    if field < 18:
        previous = ask(q - 1) if field > 6 else 0
        balance = ask(base + field % 6)
        if balance is None:
            return previous
        # An existing deficit absorbs arriving units before they can be sold.
        extra = balance if field < 12 else read(q) + min(0, balance)
        return previous + max(0, extra)

    needed = read(q)
    if not needed or ask(base + 6) >= needed:
        return 0
    if ask(base + 11) >= needed:
        lo, hi = 1, 5
    elif ask(base + 17) >= needed:
        lo, hi = 6, 11
    else:
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if ask(base + 6 + mid) >= needed:
            hi = mid
        else:
            lo = mid + 1
    return _HOURS[lo]


class _Quotes:
    """Refresh one part at a time and invalidate only the kits using it."""

    def __init__(self, initial, count):
        self.stock = list(initial)
        self.missing = object()
        self.answers = [self.missing] * count
        self.blank_part = [self.missing] * 21
        self.blank_kit = [self.missing] * 3

    def _part(self, base):
        stock, out = self.stock, self.answers
        capacity = 0
        for i in range(base, base + 6):
            hand = stock[i]
            net = None if hand is None else hand - stock[i + 6]
            out[i] = net
            if net is not None and net > 0:
                capacity += net
            out[i + 6] = capacity
        for i in range(base, base + 6):
            net = out[i]
            if net is not None:
                arrival = stock[i + 12]
                if net < 0:
                    arrival += net
                if arrival > 0:
                    capacity += arrival
            out[i + 12] = capacity
        for i in range(base + 18, base + 21):
            slot = bisect_left(out, stock[i], base + 6, base + 18)
            out[i] = _HOURS[slot - base - 6]

    def _kit(self, k):
        start = k * 15 * 21
        stop = start + 20 * 21
        out = self.answers
        for base in range(start, stop, 21):
            if out[base] is self.missing:
                self._part(base)
        for option in range(3):
            times = out[start + 18 + option:stop:21]
            out[_KIT + 3 * k + option] = None if None in times else max(times)

    def apply(self, edits, requests):
        stock, out, missing = self.stock, self.answers, self.missing
        for i, x in edits.items():
            if type(stock[i]) is type(x) and stock[i] == x:
                continue
            stock[i] = x
            part = i // 21
            base = part * 21
            # A cached kit always has all 20 parts cached, even on shortage.
            if out[base] is missing:
                continue
            out[base:base + 21] = self.blank_part
            kit, offset = divmod(part, 15)
            pos = _KIT + kit * 3
            if kit < _KITS:
                out[pos:pos + 3] = self.blank_kit
            if kit and offset < 5:
                out[pos - 3:pos] = self.blank_kit

        for q in requests:
            if out[q] is missing:
                if q < _KIT:
                    self._part(q - q % 21)
                else:
                    self._kit((q - _KIT) // 3)
        if len(requests) < 2:
            return (out[requests[0]],) if requests else ()
        return itemgetter(*requests)(out)


def special(initial, count, compute):
    return _Quotes(initial, count)


def _page(kit, option=None):
    ids = []
    fields = (17, 11, 18, 19, 20) if option is None else (18 + option,)
    for k in (kit, kit + 1):
        summary = _KIT + 3 * k
        if option is not None:
            ids.append(summary + option)  # compact view leads with the kit quote
        for p in range(15 * k, 15 * k + 20):
            ids.extend(21 * p + field for field in fields)
        if option is None:
            ids.extend(range(summary, summary + 3))
    return tuple(ids)


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    raw = []
    for _ in range(_PARTS):
        raw.extend(2 + draw(36) for _ in range(6))  # stock on hand
        raw.extend(draw(18) for _ in range(6))      # previous commitments
        raw.extend(draw(20) for _ in range(6))      # confirmed receipts
        raw.extend((draw(7), 8 + draw(35), 48 + draw(43)))  # repair, pilot, full run

    initial = tuple(raw)
    frames = []

    def record(edits, page):
        for i, x in edits.items():
            raw[i] = x
        frames.append((edits, page))

    # A buyer moves through neighbouring variants while reservations arrive.
    for k in range(_KITS - 1):
        edits = {}
        for _ in range(5):
            i = 21 * draw(_PARTS) + 6 + draw(6)
            edits[i] = edits.get(i, raw[i]) + 1 + draw(5)
        # Post a delivery in the area under review.
        slot = 21 * (15 * k + draw(35)) + draw(6)
        edits[slot] = raw[slot] + raw[slot + 12]
        edits[slot + 12] = 0
        record(edits, _page(k))

    # Follow up on one shared component per comparison. Hide the local
    # count during a recount, then update its obligations while off screen.
    for review in range(16):
        k = 3 * review + draw(2)
        base = 21 * (15 * (k + 1) + draw(5))
        hand = raw[base]
        record({base: None}, _page(k, 0))
        record({base + 6: raw[base + 6] + 2, base + 12: raw[base + 12] + 4}, ())
        record({base + 19: 8 + draw(35)}, _page(k, 1))
        record({base: hand + draw(3) - 1, base + 20: 48 + draw(43)}, _page(k, 2))

    return {"kit-availability": (initial, _KIT + 3 * _KITS, _compute, frames)}
