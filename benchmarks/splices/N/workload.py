"""A live exception report for a one-byte-per-bin warehouse inventory."""

from random import Random


_EMPTY, _RECOUNT, _BLOCKED, _UNSEEN = 0, 253, 254, 255


def scan(data):
    return (len(data), data.count(_EMPTY), data.count(_RECOUNT),
            data.count(_BLOCKED), data.count(_UNSEEN))


def merge(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3], a[4] + b[4])


class _Inventory:
    __slots__ = ("_bins", "_report", "__weakref__")

    def __init__(self, initial):
        self._bins = bytearray(initial)
        self._report = scan(initial)

    def value(self):
        return self._report

    def replace(self, start, stop, data):
        bins = self._bins
        size, empty, recount, blocked, unseen = self._report
        removed = stop - start

        if removed == len(data) == 1:
            old, new = bins[start], data[0]
            bins[start] = new
            if old == new or (0 < old < _RECOUNT and 0 < new < _RECOUNT):
                return self._report
            self._report = (size, empty + (new == _EMPTY) - (old == _EMPTY),
                            recount + (new == _RECOUNT) - (old == _RECOUNT),
                            blocked + (new == _BLOCKED) - (old == _BLOCKED),
                            unseen + (new == _UNSEEN) - (old == _UNSEEN))
        elif removed == len(data) and bins.startswith(data, start):
            return self._report
        elif removed == size:
            self._bins = bytearray(data)
            self._report = scan(data)
        elif removed > size - removed:
            # Fewer old bins survive than disappear. Count the survivors instead.
            bins[start:stop] = data
            self._report = scan(bins)
        else:
            if removed:
                empty -= bins.count(_EMPTY, start, stop)
                recount -= bins.count(_RECOUNT, start, stop)
                blocked -= bins.count(_BLOCKED, start, stop)
                unseen -= bins.count(_UNSEEN, start, stop)
            if data:
                empty += data.count(_EMPTY)
                recount += data.count(_RECOUNT)
                blocked += data.count(_BLOCKED)
                unseen += data.count(_UNSEEN)
            bins[start:stop] = data
            self._report = (len(bins), empty, recount, blocked, unseen)
        return self._report


def special(initial, scan, merge):
    """Use the inventory format directly, without retaining callbacks."""
    return _Inventory(initial)


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # A surveyed shelf usually has low positive stock, sometimes empty bins
    # or a discrepancy. Access restrictions can affect a whole shelf.
    readings = bytes(8) + bytes(range(1, 56)) + bytes([_RECOUNT])

    def survey():
        return bytes(readings[pick(len(readings))] for _ in range(16))

    def rack(shelves):
        parts = []
        for _ in range(shelves):
            mode = pick(32)
            if mode < 3:
                parts.append(bytes([_BLOCKED if mode == 0 else _UNSEEN]) * 16)
            else:
                parts.append(survey())
        return b"".join(parts)

    racks = [rack(12 + pick(9)) for _ in range(512)]
    initial = b"".join(racks)
    edits = []
    for _ in range(16):
        # Six jobs from different parts of the current inventory per round.
        bands = sorted(range(8), key=lambda _: rng.random())
        for job, band in enumerate(bands[:6]):
            lo = len(racks) * band // 8
            hi = len(racks) * (band + 1) // 8
            pos = lo + pick(hi - lo)
            offset = sum(map(len, racks[:pos]))
            old = racks[pos]
            shelves = len(old) // 16
            if job == 0:  # New rack enters the inventory.
                payload = rack(12 + pick(9))
                racks.insert(pos, payload)
                edits.append((offset, offset, payload))
                continue
            if job == 5:  # Retire a rack.
                racks.pop(pos)
                edits.append((offset, offset + len(old), b""))
                continue

            if job == 1:  # Correct one bin or flag a mismatch.
                start = pick(len(old))
                stop = start + 1
                code = _RECOUNT if 0 < old[start] < _RECOUNT else 1 + pick(55)
                payload = bytes([code])
            elif job == 2:  # Suspend access to adjacent shelves.
                width = 1 + pick(3)
                start = 16 * pick(shelves - width + 1)
                stop = start + 16 * width
                payload = bytes([_BLOCKED]) * (stop - start)
            elif job == 3:  # Revised rack plan with a different shelf count.
                start, stop = 0, len(old)
                new_count = 12 + (shelves - 12 + 1 + pick(8)) % 9
                payload = rack(new_count)
            else:  # Enter fresh readings for one shelf.
                start = 16 * pick(shelves)
                stop = start + 16
                payload = survey()
            edits.append((offset + start, offset + stop, payload))
            racks[pos] = old[:start] + payload + old[stop:]

    return {"rack-inventory": (initial, scan, merge, edits)}
