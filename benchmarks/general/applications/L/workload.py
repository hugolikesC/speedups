"""Counts and row numbers for a delivery depot's held parcels."""

from random import Random


_MARK = b"|HOLD\n"
_EDGE = 5


def cases(seed):
    draw = Random(seed).getrandbits

    def pick(n):
        return draw(32) % n

    snapshots = []
    pending = []
    serial = 0
    for _ in range(4):
        for _ in range(800 + pick(100)):
            serial += 1
            route = 1 + pick(32)
            grams = 100 + pick(28000)
            pending.append((route, serial, grams))

        # Each departure takes the cleared parcels. The remaining ones
        # appear again at the next review alongside the new arrivals.
        lines = []
        carry = []
        for route, parcel, grams in sorted(pending):
            gate = pick(100)
            status = b"HOLD" if gate < 2 else b"WAIT" if gate < 14 else b"LOAD"
            if status != b"LOAD":
                carry.append((route, parcel, grams))
            door = 1 + (route - 1) % 8
            lines.append(b"BX%06d|R%02d|D%02d|%dg|%s\n" %
                         (parcel, route, door, grams, status))
        snapshots.append(b"".join(lines))
        pending = carry
    return {"Held parcels across loading manifests": tuple(snapshots)}


def scan(data):
    """Return complete rows, holds, first and last held rows, and both edges."""
    rows = data.count(b"\n")
    holds = data.count(_MARK)
    first = last = 0
    if holds:
        first = 1 + data.count(b"\n", 0, data.find(_MARK))
        if holds == 1:
            last = first
        else:
            last = rows - data.count(b"\n", data.rfind(_MARK) + len(_MARK))
    return rows, holds, first, last, data[:_EDGE], data[-_EDGE:]


def merge(a, b):
    rows, holds, first, last, head, tail = a
    more, count, start, end, front, back = b
    if not head:
        return b
    if not front:
        return a

    # Both edges are shorter than a marker. A marker straddling the cut
    # ends at the first newline in b, before any marker wholly in b.
    if _MARK in tail + front:
        holds += 1
        last = rows + 1
        if not first:
            first = last
    if count:
        if not first:
            first = rows + start
        last = rows + end
    if len(head) < _EDGE:
        head = (head + front)[:_EDGE]
    if len(back) < _EDGE:
        back = (tail + back)[-_EDGE:]
    return rows + more, holds + count, first, last, head, back


class _Manifest:
    __slots__ = ()

    def apply(self, data):
        # Find the outer held rows, then count only between their markers.
        head, tail = data[:_EDGE], data[-_EDGE:]
        left = data.find(_MARK)
        if left < 0:
            return data.count(b"\n"), 0, 0, 0, head, tail

        first = 1 + data.count(b"\n", 0, left)
        after = left + len(_MARK)
        right = data.rfind(_MARK, after)
        if right < 0:
            rows = first + data.count(b"\n", after)
            return rows, 1, first, first, head, tail

        holds = 2 + data.count(_MARK, after, right)
        last = first + 1 + data.count(b"\n", after, right)
        rows = last + data.count(b"\n", right + len(_MARK))
        return rows, holds, first, last, head, tail


def special():
    return _Manifest()
