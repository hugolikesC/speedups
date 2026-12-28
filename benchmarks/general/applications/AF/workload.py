"""Remaining work at eight stations in a furniture factory."""

from operator import add
from random import Random


_WIDTH = 8
_PAGE = 128 * _WIDTH


def _loads(data):
    return tuple(sum(data[j::_WIDTH]) for j in range(_WIDTH))


def scan(data):
    return len(data), _loads(data)


def merge(a, b):
    size, left = a
    count, right = b
    shift = size % _WIDTH
    if shift:
        right = right[-shift:] + right[:-shift]
    return size + count, tuple(map(add, left, right))


class _StationTotals:
    def __init__(self):
        self.pages = []
        self.loads = []
        self.answer = scan(b"")

    def apply(self, data):
        size = len(data)
        pages, loads = self.pages, self.loads
        changed = size != self.answer[0]
        if changed:
            # Only complete pages in the common extent retain their lengths.
            keep = min(size, self.answer[0]) // _PAGE
            del pages[keep:]
            del loads[keep:]

        for j, old in enumerate(pages):
            start = j * _PAGE
            if not data.startswith(old, start):
                page = data[start:start + _PAGE]
                pages[j] = page
                loads[j] = _loads(page)
                changed = True

        if not changed:
            return self.answer
        for start in range(len(pages) * _PAGE, size, _PAGE):
            page = data[start:start + _PAGE]
            pages.append(page)
            loads.append(_loads(page))

        # Page starts coincide with record boundaries, even for a short tail.
        totals = tuple(map(sum, zip(*loads))) if loads else (0,) * _WIDTH
        self.answer = size, totals
        return self.answer


def special():
    return _StationTotals()


# Five-minute blocks per lot for four production routes.
_ROUTES = (
    (2, 1, 2, 1, 0, 0, 3, 1),
    (3, 2, 0, 1, 2, 4, 2, 1),
    (1, 0, 1, 2, 0, 0, 2, 1),
    (2, 3, 0, 0, 3, 2, 0, 1),
)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def ticket(completed):
        route = _ROUTES[draw(len(_ROUTES))]
        lots = 1 + draw(18)
        return bytes(lots*rate if j >= completed else 0
                     for j, rate in enumerate(route))

    # The first part of the queue is already on the shop floor.
    jobs = [ticket(draw(8) if i < 320 else 0) for i in range(3000 + draw(300))]
    snapshots = [b""]
    for shift in range(3):
        if shift:
            # Reconcile closed orders and reprioritize the waiting backlog.
            jobs = [job for job in jobs if any(job)]
            for i in range(len(jobs)-1, 320, -1):
                j = 320 + draw(i - 319)
                jobs[i], jobs[j] = jobs[j], jobs[i]
        snapshots.append(b"".join(jobs))

        for _ in range(12):
            for _ in range(1 + draw(4)):
                event = draw(12)
                if event == 0:
                    jobs.append(ticket(0))
                    continue
                if event < 9:
                    # An operator reports progress at the first pending station.
                    i = draw(320)
                    work = bytearray(jobs[i])
                    for station, blocks in enumerate(work):
                        if blocks:
                            work[station] = max(0, blocks - 1 - draw(12))
                            break
                else:
                    # A revised estimate for a waiting order.
                    i = 320 + draw(len(jobs) - 320)
                    work = bytearray(jobs[i])
                    station = draw(8)
                    work[station] = min(255, work[station] + 1 + draw(6))
                jobs[i] = bytes(work)
            snapshots.append(b"".join(jobs))

    return {"Remaining work by factory station": tuple(snapshots)}
