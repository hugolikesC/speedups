"""A shelf route report over successive complete inventory exports."""

from random import Random


_OUT = b"\tOUT\n"
_LOW = b"\tLOW\n"
_EDGE = 4                    # Longest proper prefix of either marker
_SHOW = 24                   # Bytes of item details to show
_KEEP = _SHOW + _EDGE
_ABSENT = (0, None)


def _preview(data, pos):
    """Up to 24 bytes on the same line just before a status marker."""
    return data[max(0, pos - _SHOW):pos].rsplit(b"\n", 1)[-1]


def _notice(data, marker):
    count = data.count(marker)
    if not count:
        return _ABSENT
    pos = data.find(marker)
    return count, (1 + data.count(b"\n", 0, pos), _preview(data, pos))


def scan(data):
    """Complete row count, OUT and LOW notices, head and open line suffix."""
    return (data.count(b"\n"), _notice(data, _OUT), _notice(data, _LOW),
            data[:_EDGE], data[-_KEEP:].rsplit(b"\n", 1)[-1])


def _combine(a, b, rows, tail, bridge, marker):
    pos = bridge.find(marker)
    total = a[0] + b[0] + (pos >= 0)
    if a[0]:
        first = a[1]
    elif pos >= 0:
        first = rows + 1, bridge[max(0, pos - _SHOW):pos]
    elif b[0]:
        line, details = b[1]
        if line == 1:
            details = (tail + details)[-_SHOW:]
        first = rows + line, details
    else:
        return _ABSENT
    return total, first


def merge(a, b):
    """Join adjacent summaries in stream order, including broken lines."""
    rows, out, low, head, tail = a
    more, out2, low2, head2, tail2 = b
    bridge = tail + head2
    return (rows + more,
            _combine(out, out2, rows, tail, bridge, _OUT),
            _combine(low, low2, rows, tail, bridge, _LOW),
            (head + head2)[:_EDGE],
            tail2 if more else (tail + tail2)[-_KEEP:])


class _RouteReport:
    __slots__ = ()

    def apply(self, data):
        # Locate each first match before counting the rest. Process the
        # matches in offset order so the LF count ranges are disjoint.
        i, j = data.find(_OUT), data.find(_LOW)
        swap = j < i
        if swap:
            i, j, early, late = j, i, _LOW, _OUT
        else:
            early, late = _OUT, _LOW
        rows = start = 0
        first = second = _ABSENT
        if i >= 0:
            rows = 1 + data.count(b"\n", 0, i)
            start = i + len(early)
            first = 1 + data.count(early, start), (rows, _preview(data, i))
        if j >= 0:
            rows += 1 + data.count(b"\n", start, j)
            start = j + len(late)
            second = 1 + data.count(late, start), (rows, _preview(data, j))
        rows += data.count(b"\n", start)
        if swap:
            first, second = second, first
        return (rows, first, second, data[:_EDGE],
                data[-_KEEP:].rsplit(b"\n", 1)[-1])


def special():
    """An online reader with no index to build or previous sheet to retain."""
    return _RouteReport()


def _route(rng, section):
    # Aisles have 24 bays of eight shelf positions. Each item occupies one.
    slots = rng.randint(7, 10) * 24 * 8
    codes = rng.sample(range(10000000, 100000000), slots)
    records = []
    for number, code in enumerate(codes):
        aisle, offset = divmod(number, 24 * 8)
        bay, bin_id = divmod(offset, 8)
        shelf = f"{section}{aisle + 1:02d}-{bay + 1:02d}-{bin_id + 1}"
        records.append((shelf, code, rng.randrange(49), rng.randint(2, 9)))
    return records


def _export(records):
    lines = []
    for shelf, code, qty, minimum in records:
        state = "OUT" if not qty else "LOW" if qty < minimum else "OK"
        lines.append(f"{shelf}\tP{code}\t{qty}\t{minimum}\t{state}\n")
    return "".join(lines).encode("ascii")


def cases(seed):
    rng = Random(seed)
    first = _export(_route(rng, "A"))
    records = _route(rng, "B")
    second = _export(records)
    # One recount covers three consecutive bays in a single aisle.
    start = rng.randrange(len(records) // 24) * 24
    for i in range(start, start + 24):
        shelf, code, qty, minimum = records[i]
        records[i] = shelf, code, max(0, qty + rng.choice((-2, -1, 1, 2))), minimum
    revised = _export(records)
    third = _export(_route(rng, "C"))
    # Section D currently has no assigned shelves.
    last = _export(_route(rng, "E"))
    return {"Shelf replenishment by route": (first, second, revised, third, b"", last)}
