"""Synthetic print spooler activity and literal searches over a log snapshot."""

from bisect import bisect_left, bisect_right
from heapq import merge
from random import Random


_FAULTS = (b"paper_out", b"jam")
_STATES = (b"queued", b"printing", b"done", b"resumed", b"cancelled") + _FAULTS


def _events(device, rng):
    gap = rng.randrange(15, 121)
    seconds_per_page = rng.randrange(1, 5)
    fault_percent = rng.randrange(3, 16)
    serial = rng.randrange(10000, 60000)
    stamp = rng.randrange(30)
    while True:
        job = b"job=%s-%05d " % (device, serial)
        pages = rng.choice((1, 1, 1, 2, 2, 3, 4, 6, 10, 20, 40))
        yield stamp, device, b"queued", job, pages
        stamp += rng.randrange(1, 6)
        yield stamp, device, b"printing", job, pages
        if rng.randrange(100) < fault_percent:
            finished = rng.randrange(pages)
            stamp += finished * seconds_per_page + 1
            yield stamp, device, rng.choice(_FAULTS), job, pages
            stamp += rng.randrange(15, 181)
            if rng.randrange(4) == 0:
                yield stamp, device, b"cancelled", job, pages
            else:
                yield stamp, device, b"resumed", job, pages
                stamp += (pages - finished) * seconds_per_page
                yield stamp, device, b"done", job, pages
        else:
            stamp += pages * seconds_per_page
            yield stamp, device, b"done", job, pages
        serial += 1
        stamp += rng.randrange(1, gap + 1)


def generate(seed, n, q):
    """Return the first n bytes of a spooler log and q half-open searches."""
    if n < 1 or q < 0:
        raise ValueError("expected n >= 1 and q >= 0")
    rng = Random(seed)
    devices = tuple(b"p%02d" % i for i in range(rng.randrange(3, 8)))
    streams = tuple(_events(d, Random(rng.getrandbits(64))) for d in devices)

    data = bytearray()
    stamps, offsets, jobs = [], [], []
    for stamp, device, state, job, pages in merge(*streams):
        stamps.append(stamp)
        offsets.append(len(data))
        jobs.append(job)
        line = b"%08d queue=%s state=%s %spages=%d\n" % (stamp, device, state, job, pages)
        data.extend(line[:n - len(data)])
        if len(data) == n:
            break
    offsets.append(n)

    def request():
        topic = rng.randrange(10)
        if topic < 2:
            return 0, n, rng.choice(jobs)

        queue = b"queue=%s " % rng.choice(devices)
        status = b"state=%s " % rng.choice(_STATES)
        if topic < 5:
            word = status
        elif topic < 7:
            word = queue
        else:
            word = queue + status

        # Include every event in the chosen final second, even on ties.
        end = stamps[-1] if rng.randrange(2) else rng.choice(stamps)
        start = end + 1 - rng.choice((60, 300, 900))
        left = offsets[bisect_left(stamps, start)]
        right = offsets[bisect_right(stamps, end)]
        return left, right, word

    return bytes(data), tuple(request() for _ in range(q))
