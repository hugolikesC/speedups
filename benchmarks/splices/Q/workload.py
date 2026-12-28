"""Largest forward rise in an editable tape of unsigned, one-byte ticks."""

from random import Random


def _bounds(buf, low, high):
    # The supplied range contains every tick, but its endpoints may be absent.
    while (first := buf.find(low)) < 0:
        low += 1
    while (last := buf.rfind(high)) < 0:
        high -= 1
    return low, high, first <= last


def _ordered(buf, low, high):
    """Find the best rise and one entry price when the extremes are reversed."""
    # Successive lower sales matter only if they extend farther to the right.
    sales = []
    start = 0
    for price in range(high, low - 1, -1):
        pos = buf.rfind(price, start)
        if pos >= 0:
            sales.append((pos, price))
            start = pos + 1
            if start == len(buf):
                break

    # Successive higher entries matter only if they appear farther to the left.
    gain, entry = 0, low
    stop = len(buf)
    for price in range(low, high):
        if price + gain >= high:
            break
        pos = buf.find(price, 0, stop)
        if pos < 0:
            continue
        stop = pos
        while len(sales) > 1 and sales[-2][0] >= pos:
            sales.pop()
        rise = sales[-1][1] - price
        if rise > gain:
            gain, entry = rise, price
        if not stop:
            break
    return gain, entry


def _measure(data):
    n = len(data)
    if not n:
        return (0, None, None, 0), None
    # Avoid probing the byte alphabet for small pieces.
    if n < 2048:
        low = high = entry = target = data[0]
        gain = 0
        for price in data:
            if price < low:
                low = price
                target = low + gain
            elif price > target:
                # target = low + gain never exceeds the running high.
                entry = low
                target = price
                gain = price - low
                if price > high:
                    high = price
    else:
        low, high, ordered = _bounds(data, 0, 255)
        gain, entry = (high - low, low) if ordered else _ordered(data, low, high)
    return (n, low, high, gain), entry


def scan(data):
    return _measure(data)[0]


def merge(left, right):
    n, low1, high1, gain1 = left
    m, low2, high2, gain2 = right
    if not n:
        return right
    if not m:
        return left
    gain = max(gain1, gain2, high2 - low1)
    return n + m, min(low1, low2), max(high1, high2), gain


class _Tape:
    __slots__ = ("buf", "summary", "entry")

    def __init__(self, initial):
        self.buf = bytearray(initial)
        self.summary, self.entry = _measure(initial)

    def value(self):
        return self.summary

    def replace(self, start, stop, data):
        buf = self.buf
        if stop - start == len(data) and buf.startswith(data, start):
            return self.summary
        buf[start:stop] = data
        n = len(buf)
        if n == len(data) or n < 256:
            self.summary, self.entry = _measure(buf)
            return self.summary

        _, low, high, old_gain = self.summary
        (size, part_low, part_high, inside), buy = _measure(data)
        if size:
            low, high = min(low, part_low), max(high, part_high)
        low, high, ordered = _bounds(buf, low, high)
        entry = self.entry
        if ordered:
            gain, entry = high - low, low
        else:
            # Any rise above the old bound must use at least one new tick.
            gain = old_gain
            if size:
                if inside >= gain:
                    gain, entry = inside, buy
                # Seek only prefix entries or suffix sales that improve gain.
                if start and part_high - low > gain:
                    for price in range(low, part_high - gain):
                        if buf.find(price, 0, start) >= 0:
                            gain, entry = part_high - price, price
                            break
                end = start + size
                if end < n and high - part_low > gain:
                    for price in range(high, part_low + gain, -1):
                        if buf.rfind(price, end) >= 0:
                            gain, entry = price - part_low, part_low
                            break
            # Only a deletion can destroy the old pair. Any rise selected
            # from the inserted ticks already has an actual witness.
            if stop > start and gain == old_gain and gain > inside:
                if not (0 <= buf.find(entry) < buf.rfind(entry + gain)):
                    gain, entry = _ordered(buf, low, high)
        self.entry = entry if gain else low
        self.summary = n, low, high, gain
        return self.summary


def special(initial, scan, merge):
    return _Tape(initial)


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def ticks(price, size):
        steps = (-2, -1, -1, 0, 0, 0, 0, 1, 1, 2)
        out = bytearray()
        for _ in range(size):
            price = min(255, max(0, price + steps[draw(len(steps))]))
            out.append(price)
        return bytes(out)

    initial = ticks(96 + draw(64), 16384)
    current = bytearray(initial)
    edits = []

    def splice(start, stop, data):
        edits.append((start, stop, data))
        current[start:stop] = data

    for _ in range(16):
        # A batch includes a retransmitted packet, removed on reconciliation.
        batch = ticks(current[-1], 768 + draw(768))
        size = 1 + draw(32)
        cut = size + draw(len(batch) - size)
        duplicate = len(current) + cut
        splice(len(current), len(current), batch[:cut] + batch[cut - size:])
        splice(duplicate, duplicate + size, b"")

        # Fill a late packet, revise a questionable stretch and expire old ticks.
        pos = 1 + draw(len(current) - 1)
        splice(pos, pos, ticks(current[pos - 1], 1 + draw(64)))
        center = current.index(min(current)) if draw(2) else current.rindex(max(current))
        width = 8 + draw(96)
        pos = min(len(current) - width, max(0, center - width // 2))
        splice(pos, pos + width, ticks(current[max(0, pos - 1)], width))
        splice(0, len(current) - len(initial), b"")
    return {"tick-tape": (initial, scan, merge, edits)}
