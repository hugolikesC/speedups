"""Validate log consistency and the shape of each generated batch."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


_LINE = re.compile(
    rb"(\d{8}) queue=(p\d{2}) state=([a-z_]+) job=(p\d{2}-\d{5}) pages=(\d+)\n"
)
_NEXT = {
    None: (b"queued",),
    b"queued": (b"printing",),
    b"printing": (b"done", b"paper_out", b"jam"),
    b"paper_out": (b"resumed", b"cancelled"),
    b"jam": (b"resumed", b"cancelled"),
    b"resumed": (b"done",),
    b"cancelled": (b"queued",),
    b"done": (b"queued",),
}


def inspect_log(seed, data):
    # Extend the snapshot enough to read even a truncated final event.
    extended, _ = generate(seed, len(data) + 96, 0)
    assert extended.startswith(data)
    boundaries = {0, len(data)}
    jobs = set()
    active = {}
    previous = -1
    position = 0
    while position < len(data):
        line = _LINE.match(extended, position)
        assert line is not None
        seconds, device, state, job, pages = line.groups()
        stamp = int(seconds)
        assert stamp >= previous
        if stamp != previous:
            boundaries.add(position)
        assert job.startswith(device + b"-") and int(pages) > 0
        last, old_job, old_pages = active.get(device, (None, None, None))
        assert state in _NEXT[last]
        if state == b"queued":
            assert job not in jobs
            jobs.add(job)
        else:
            assert job == old_job and pages == old_pages
        active[device] = state, job, pages
        previous = stamp
        position = line.end()
    return boundaries, jobs


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    data, requests = batch
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    boundaries, jobs = inspect_log(seed, data)
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int and 0 <= left <= right <= n
        assert left in boundaries and right in boundaries
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert word.startswith((b"job=", b"queue=", b"state=")) and word.endswith(b" ")
        if word.startswith(b"job="):
            assert (left, right) == (0, n) and word[4:-1] in jobs
    if q >= 30:
        assert len({len(word) for _, _, word in requests}) > 1
    if n >= 3000 and q:
        assert any(left > 0 for left, _, _ in requests)
        assert any(right < n for _, right, _ in requests)


def main():
    for seed in (0, 1, 27, 983):
        for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(0, 3000, 0)[0] != generate(1, 3000, 0)[0]
    print("All checks passed")


if __name__ == "__main__":
    main()
