"""First available work orders in a rolling building maintenance schedule."""

from random import Random


_OPEN = (b"\x1eO|PT|", b"\x1eO|FL|", b"\x1eO|BL|", b"\x1eO|CB|")
_NONE = (None, None, None, None)
_TASKS = (
    (b"PT", (b"paint alcove", b"touch up trim", b"repaint display wall")),
    (b"FL", (b"patch carpet", b"polish floor", b"replace vinyl tile")),
    (b"BL", (b"adjust blind", b"replace slat", b"fit roller shade")),
    (b"CB", (b"align drawer", b"refinish shelf", b"replace cabinet handle")),
)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    serial = 100000 + pick(700000)
    days = []
    snapshots = []
    for day in range(1, 11):
        if len(days) == 5:
            days.pop(0)
            for orders in days:
                for i, line in enumerate(orders):
                    if line[1:2] == b"O" and pick(4) == 0:
                        orders[i] = b"\x1eA" + line[2:]
                    elif line[1:2] == b"H" and pick(5) == 0:
                        orders[i] = b"\x1eO" + line[2:]

        incoming = []
        for _ in range(110 + pick(31)):
            building, level = 1 + pick(18), 1 + pick(8)
            trade, tasks = _TASKS[pick(len(_TASKS))]
            status = (b"O", b"O", b"A", b"A", b"H")[pick(5)]
            serial += 1
            line = b"\x1e%s|%s|%06d|D%02d|B%02d|L%02d|%s\n" % (
                status, trade, serial, day, building, level, tasks[pick(len(tasks))])
            incoming.append((building, level, serial, line))
        incoming.sort()
        days.append([entry[3] for entry in incoming])
        if len(days) == 5:
            snapshots.append(b"".join(line for orders in days for line in orders))
    return {"First open maintenance orders by trade": tuple(snapshots)}


def _matches(data):
    # A marker is eligible only if six bytes follow it.
    if len(data) < 12:
        return _NONE
    stop = len(data) - 6
    hits = []
    for marker in _OPEN:
        i = data.find(marker, 0, stop)
        hits.append(None if i < 0 else (i, data[i + 6:i + 12]))
    return tuple(hits)


def scan(data):
    return len(data), data[:11], data[-11:], _matches(data)


def merge(a, b):
    n, head, tail, left = a
    m, front, back, right = b
    if not n:
        return b
    if not m:
        return a
    hits = left
    if None in left:
        # Each side contributes at most 11 bytes, so every complete
        # 12-byte header found here crosses this particular join.
        across = _matches(tail + front)
        combined = []
        for x, y, z in zip(left, across, right):
            if x is not None:
                combined.append(x)
            elif y is not None:
                combined.append((n - len(tail) + y[0], y[1]))
            elif z is not None:
                combined.append((n + z[0], z[1]))
            else:
                combined.append(None)
        hits = tuple(combined)
    return n + m, (head + front)[:11], (tail + back)[-11:], hits


class _Dispatch:
    __slots__ = ()

    def apply(self, data):
        # The dispatcher has exactly four destinations. Each native search
        # stops at its first eligible header and uses the original buffer.
        n = len(data)
        if n < 12:
            return n, data, data, _NONE
        find = data.find
        stop = n - 6
        p = find(_OPEN[0], 0, stop)
        f = find(_OPEN[1], 0, stop)
        b = find(_OPEN[2], 0, stop)
        c = find(_OPEN[3], 0, stop)
        return n, data[:11], data[-11:], (
            None if p < 0 else (p, data[p + 6:p + 12]),
            None if f < 0 else (f, data[f + 6:f + 12]),
            None if b < 0 else (b, data[b + 6:b + 12]),
            None if c < 0 else (c, data[c + 6:c + 12]),
        )


def special():
    return _Dispatch()
