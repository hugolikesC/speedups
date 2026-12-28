"""Full snapshots of a rolling ingest log. Count record starts tagged EVT."""

from random import Random


_MARK = b"\x1eEVT|"
_EDGE = len(_MARK) - 1
_ANCHOR = 32


def scan(data):
    return data.count(_MARK), data[:_EDGE], data[-_EDGE:]


def merge(left, right):
    a, head_a, tail_a = left
    b, head_b, tail_b = right
    crossing = (tail_a + head_b).count(_MARK)
    return (a + b + crossing, (head_a + head_b)[:_EDGE],
            (tail_a + tail_b)[-_EDGE:])


def _updated(old, hits, new):
    m, n = len(old), len(new)
    if new.startswith(old):
        # Count starts whose last byte was missing before this append.
        return hits + new.count(_MARK, max(0, m - _EDGE))
    if n <= m // 2:
        return new.count(_MARK)
    if old.startswith(new):
        return hits - old.count(_MARK, max(0, n - _EDGE))

    # Try one rotation keeping at least half the old log. The anchor
    # proposes a cut only. Verify every retained byte before reusing hits.
    if m >= 2 * _ANCHOR:
        cut = old.find(new[:_ANCHOR], max(1, m - n), m // 2 + _ANCHOR)
        if cut != -1 and new.startswith(old[cut:]):
            removed = old.count(_MARK, 0, cut + _EDGE)
            added = new.count(_MARK, m - cut - _EDGE)
            return hits - removed + added
    return new.count(_MARK)


class _Counter:
    def __init__(self):
        self._last = b""
        self._hits = 0

    def apply(self, data):
        self._hits = _updated(self._last, self._hits, data)
        self._last = data
        return self._hits, data[:_EDGE], data[-_EDGE:]


def special(scan, merge):
    """Implement the fixed EVT summary directly, independent of callbacks."""
    return _Counter()


def _rows(draw):
    serial = 0
    while True:
        serial += 1
        tag = _MARK if serial % 5 else b"\x1eACK|"
        yield tag + b"%06d|node-%02d|%d|%d\n" % (
            serial, draw(32), draw(100000), draw(1000000))


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    rows = _rows(draw)
    documents = []
    log = b""
    for step in range(56):
        if step in (17, 43):
            # Roll back a bad batch to a complete row.
            end = log.rindex(b"\n", 0, -(1000 + draw(8000)))
            log = log[:end + 1]
        else:
            if step == 0:
                size = 1700 + draw(250)
            elif step % 14 == 8:
                size = 1200 + draw(480)
            else:
                size = 2 + draw(240)
            log += b"".join(next(rows) for _ in range(size))
            if len(log) > 110000:
                start = log.index(b"\n", -(70000 + draw(20000)))
                log = log[start + 1:]
            if step % 7 == 0:
                # A packet boundary falls inside the last event header.
                split = log.rindex(_MARK) + 1 + draw(_EDGE)
                documents.append(log[:split])
        documents.append(log)
    return {"ingest-log": (scan, merge, documents)}
