"""Live basketball possession time and distance from rolling tracker snapshots."""

from random import Random


_EMPTY = (None, None, ())


def _freeze(data, totals):
    if not data:
        return _EMPTY
    rows = tuple((slot, n, distance) for slot, (n, distance) in sorted(totals.items()))
    return data[0], data[-1], rows


def _update(totals, data, sign):
    # Only an adjacent high byte and low byte form a sample.
    marker = 0
    for value in data:
        if value >= 128:
            marker = value
        elif marker:
            slot = marker - 128
            row = totals.get(slot)
            if row is None:
                totals[slot] = [1, value]
            else:
                row[0] += sign
                row[1] += sign * value
                if not row[0]:
                    del totals[slot]
            marker = 0


def scan(data):
    totals = {}
    _update(totals, data, 1)
    return _freeze(data, totals)


def merge(a, b):
    first, left, x = a
    right, last, y = b
    if first is None:
        return b
    if right is None:
        return a
    totals = {slot: (n, dist) for slot, n, dist in x}
    for slot, n, dist in y:
        count, length = totals.get(slot, (0, 0))
        totals[slot] = count + n, length + dist
    if left >= 128 and right < 128:
        slot = left - 128
        count, length = totals.get(slot, (0, 0))
        totals[slot] = count + 1, length + right
    rows = tuple((slot, n, dist) for slot, (n, dist) in sorted(totals.items()))
    return first, last, rows


def _overlap(old, new):
    # A suffix of the last window may be the prefix of the new one.
    limit = min(len(old), len(new))
    if limit < 32:
        return 0
    pos = new.rfind(old[-32:], 0, limit)
    if pos >= 0:
        length = pos + 32
        if old.endswith(new[:length]):
            return length
    return 0


class _Tracker:
    __slots__ = ("old", "totals", "answer")

    def __init__(self):
        self.old = b""
        self.totals = {}
        self.answer = _EMPTY

    def apply(self, data):
        if data == self.old:
            return self.answer
        old = self.old
        keep = _overlap(old, data)
        if keep:
            # Include one shared byte at each cut to count crossing pairs.
            if keep < len(old):
                _update(self.totals, old[:len(old) - keep + 1], -1)
            if keep < len(data):
                _update(self.totals, data[keep - 1:], 1)
        else:
            self.totals.clear()
            _update(self.totals, data, 1)
        self.old = data
        self.answer = _freeze(data, self.totals)
        return self.answer


def special():
    return _Tracker()


def _period(pick):
    # Each side starts with five active slots and five on the bench.
    teams = [list(range(1, 11)), list(range(11, 21))]
    side = pick(2)
    stream = bytearray()
    while len(stream) < 24000:
        lineup = teams[side]
        if pick(3) == 0:
            out, incoming = 1 + pick(4), 5 + pick(5)
            lineup[out], lineup[incoming] = lineup[incoming], lineup[out]
        for _ in range(2 + pick(5)):
            # The primary handler initiates many plays.
            role = 0 if pick(5) < 2 else 1 + pick(4)
            header = 128 + lineup[role]
            speed = 10 + pick(46)
            for _ in range(12 + pick(55)):
                speed = max(0, min(100, speed + pick(7) - 3))
                stream.append(header)
                stream.append(speed)
            stream.extend(b"\x80\x00" * (2 + pick(7)))
        side = 1 - side
    return bytes(stream[:24000])


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    windows = []
    for _ in range(2):
        windows.append(b"")
        stream = _period(pick)
        for tick in range(1, 25):
            end = 24000 if tick == 24 else 1000 * tick + pick(201) - 100
            data = stream[max(0, end - 4800):end]
            # Some recent observations await attribution until the next refresh.
            if end % 2 == 0 and pick(4) == 0:
                data = data[:-20] + b"\x80\x00" * 10
            windows.append(data)
    return {"Basketball possession time and distance": tuple(windows)}
