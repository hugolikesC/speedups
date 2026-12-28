"""Displacement of a reversible feed drive under edits to its command log."""

from random import Random


_SWITCHES = (253, 254, 255)  # Toggle coarse steps, disengagement, reverse.
_ZERO = (0, 0, 0, 0)


def _tables():
    transitions, costs = [], []
    for state in range(8):
        unit = 8 if state & 1 else 1
        if state & 2:
            unit = 0
        if state & 4:
            unit = -unit
        transitions.append((state,) * 253 + (state ^ 1, state ^ 2, state ^ 4))
        costs.append(tuple(unit * b for b in range(253)) + (0, 0, 0))
    return tuple(transitions), tuple(costs)


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pulses(size):
        rate = 8 + draw(239)
        return bytes(rate + draw(13) - 6 for _ in range(size))

    def toggle():
        return bytes([253 + draw(3)])

    initial = b"".join(pulses(2032 + draw(32)) + toggle() for _ in range(32))
    length = len(initial)
    edits = [(0, 0, b"")]

    def splice(start, stop, data):
        nonlocal length
        edits.append((start, stop, data))
        length += len(data) - (stop - start)

    for batch in range(16):
        # Recover a packet before the current recording. A retransmitted
        # fragment appears twice until the duplicate is reconciled.
        flag = draw(3)
        packet = pulses(96 + draw(352))
        repeat = 1 + draw(24)
        cut = repeat + draw(len(packet) - repeat)
        splice(0, 0, bytes([253 + flag]) + packet[:cut] + packet[cut - repeat:])
        splice(1 + cut, 1 + cut + repeat, b"")

        # Revise pulse counts before correcting the entry switch.
        pos = 1 + draw(len(packet) - 24)
        splice(pos, pos + 16, pulses(6 + draw(19)))
        if batch % 3 == 0:
            splice(0, 1, b"")
        else:
            splice(0, 1, bytes([253 + (flag + 1 + draw(2)) % 3]))

        # Mix in arrivals and corrections elsewhere in the log.
        if batch % 4 == 0:
            splice(length, length, toggle() + pulses(64 + draw(96)))
        elif batch % 4 == 1:
            pos = draw(1024)
            splice(pos, pos, toggle())
        elif batch % 4 == 2:
            pos = length // 2 + draw(1024)
            splice(pos, pos + 5, pulses(8))
        else:
            pos = length - 128 - draw(384)
            splice(pos, pos + 20, toggle() + pulses(18))

    transitions, costs = _tables()
    return {"feed-drive-log": (initial, transitions, costs, edits)}


def _span(buf, lo, hi):
    """Summarize buf[lo:hi] in logical order. Storage runs backwards."""
    if lo == hi:
        return 0, _ZERO
    if hi - lo == 1:
        b = buf[lo]
        return (1 << (b - 253), _ZERO) if b >= 253 else (0, (b, 0, 0, 0))

    # Each switch has its own decreasing search cursor. Only advance the
    # cursor that just fired, so even consecutive switches take linear work.
    hits = [buf.rfind(c, lo, hi) for c in _SWITCHES]
    bins = [0, 0, 0, 0]
    mask = 0
    while hi > lo:
        pos = max(hits)
        first = lo if pos < 0 else pos + 1
        if first < hi:
            count = sum(buf) if first == 0 and hi == len(buf) else sum(buf[first:hi])
            bins[mask & 3] += -count if mask & 4 else count
        if pos < 0:
            break
        code = buf[pos]
        bit = code - 253
        mask ^= 1 << bit
        hi = pos
        hits[bit] = buf.rfind(code, lo, hi)
    return mask, tuple(bins)


def _parity(buf, lo, hi):
    return ((buf.count(253, lo, hi) & 1)
            | (buf.count(254, lo, hi) & 1) << 1
            | (buf.count(255, lo, hi) & 1) << 2)


def _adjust(base, mask, add, subtract=_ZERO):
    """base + T_mask(add - subtract), a signed permutation of pulse bins."""
    if mask & 4:
        add, subtract = subtract, add
    k = mask & 3
    return (base[0] + add[k] - subtract[k],
            base[1] + add[k ^ 1] - subtract[k ^ 1],
            base[2] + add[k ^ 2] - subtract[k ^ 2],
            base[3] + add[k ^ 3] - subtract[k ^ 3])


class _Drive:
    __slots__ = ("buf", "mask", "bins")

    def __init__(self, initial):
        self.buf = bytearray(initial)
        self.buf.reverse()
        self.mask, self.bins = _span(self.buf, 0, len(initial))

    def value(self):
        return self.mask, self.bins[0] + 8 * self.bins[1]

    def replace(self, start, stop, data):
        buf = self.buf
        n = len(buf)
        left, right = start, n - stop
        end = n - left
        incoming = data[::-1]
        if len(data) == stop - start and buf.startswith(incoming, right):
            return self.value()
        if stop - start >= max(left, right):
            # Both surviving ends together are no longer than the removed
            # piece plus the shorter end.
            buf[right:end] = incoming
            self.mask, self.bins = _span(buf, 0, len(buf))
            return self.value()

        old_mask, old = _span(buf, right, end)
        new_mask, new = _span(incoming, 0, len(incoming))
        delta = old_mask ^ new_mask
        if not delta and old == new:
            # Future edits can still distinguish the two byte strings.
            buf[right:end] = incoming
            return self.value()
        if not delta and left and right:
            # The unchanged suffix enters in exactly its old state.
            if left <= right:
                entry = _parity(buf, end, n)
            else:
                entry = self.mask ^ old_mask ^ _parity(buf, 0, right)
            self.bins = _adjust(self.bins, entry, new, old)
        elif left <= right:
            if left:
                mask, prefix = _span(buf, end, n)
                old = _adjust(prefix, mask, old)
                new = _adjust(prefix, mask, new)
            # Reinterpret the unchanged suffix without reading it.
            self.bins = _adjust(new, delta, self.bins, old)
        else:
            entry = self.mask ^ old_mask
            if right:
                mask, suffix = _span(buf, 0, right)
                old = _adjust(old, old_mask, suffix)
                new = _adjust(new, new_mask, suffix)
                entry ^= mask
            self.bins = _adjust(self.bins, entry, new, old)
        self.mask ^= delta
        buf[right:end] = incoming
        return self.value()


def special(initial, transitions, costs):
    return _Drive(initial)
