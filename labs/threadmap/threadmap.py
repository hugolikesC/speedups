"""One-pass execution choice for finite batches of independent thread-safe jobs."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from time import perf_counter_ns as clock
from typing import NamedTuple


class ThreadStats(NamedTuple):
    policy: str
    jobs: int
    head: int
    probe_width: int
    head_ns: int
    first_wave_ns: int
    serial_ns: int
    warm_wave_ns: int
    wave_jobs: int


def _run(fn, batch):
    result = list(map(fn, batch))
    # Python map silently ends if fn raises StopIteration.
    if len(result) != len(batch):
        raise RuntimeError("job raised StopIteration")
    return result


def _wave(pool, fn, seq, start, stop, workers, out):
    """At most workers-1 futures. The caller owns the earliest subinterval."""
    width = (stop - start + workers - 1) // workers
    futures = []
    try:
        for i in range(start + width, stop, width):
            futures.append(pool.submit(_run, fn, seq[i:min(i + width, stop)]))
        out.extend(_run(fn, seq[start:min(start + width, stop)]))
        for future in futures:
            out.extend(future.result())
    except BaseException:
        # Never repeat a partially successful range. Drain running jobs before
        # propagating the first failure in input order, including external pools.
        for future in futures:
            future.cancel()
        for future in futures:
            try:
                future.result()
            except BaseException:
                pass
        raise


class ThreadMap:
    """Map independent jobs in order. Timings influence scheduling only.

    Pass a dedicated ThreadPoolExecutor for reuse, or let the operation own one
    when it needs it. 'workers' includes the calling thread. Invoke from outside
    the supplied pool. Keep inputs stable and avoid observable ordering effects.
    """

    def __init__(self, fn, *, workers=2, executor=None):
        if type(workers) is not int or not 1 <= workers <= 8:
            raise ValueError("workers must be an integer from 1 to 8")
        if executor is not None and not isinstance(executor, ThreadPoolExecutor):
            raise TypeError("executor must be a ThreadPoolExecutor")
        self.fn, self.workers, self.executor = fn, workers, executor
        self.last = None

    def __call__(self, items):
        seq = items if type(items) in (list, tuple) else tuple(items)
        n, w, fn = len(seq), self.workers, self.fn
        if w == 1 or n < max(32, 12 * w + 4):
            result = _run(fn, seq)
            self.last = ThreadStats("direct", n, 0, 0, 0, 0, 0, 0, 0)
            return result

        head = sample = min(16, max(4, n // 64))
        it = iter(seq)
        out, head_ns = [], 0
        while True:
            t = clock()
            out.extend(map(fn, islice(it, sample)))
            pilot = clock() - t
            if len(out) != head:
                raise RuntimeError("job raised StopIteration")
            head_ns += pilot
            if pilot >= 2500 * sample and pilot * (n - head) >= 7_000_000 * sample:
                break
            # A cheap prefix can hide a costly tail. Reconsider once, using
            # actual new work only, before committing to a full serial run.
            if head == sample and n >= max(64, 16 * w):
                sample = min(128, n // 4 - head)
                head += sample
                continue
            out.extend(map(fn, it))
            if len(out) != n:
                raise RuntimeError("job raised StopIteration")
            self.last = ThreadStats("direct", n, head, 0, head_ns, 0, 0, 0, 0)
            return out

        # Aim for 1.6 ms of serial work per probe. Each of the three disjoint
        # groups consumes at most 1/12 of the post-head jobs.
        blocks = min((n - head) // (12 * w), max(1, 1_600_000 * sample // (w * pilot)))
        width = blocks * w
        a, b, c = head + width, head + 2 * width, head + 3 * width
        t = clock()
        owner = self.executor is None
        pool = ThreadPoolExecutor(max_workers=w - 1) if owner else self.executor
        try:
            _wave(pool, fn, seq, head, a, w, out)
            t1 = clock()
            out.extend(_run(fn, seq[a:b]))
            t2 = clock()
            _wave(pool, fn, seq, b, c, w, out)
            t3 = clock()
            cold, serial, warm = t1 - t, t2 - t1, t3 - t2

            # Require 15% higher throughput on the better wave and enough
            # projected savings to cover excess time in the slower wave.
            # Cap a serial outlier against the pilot unless the second
            # sample already exposed a change in workload.
            base = min(serial, (pilot * width * 5) // (4 * sample)) if head == sample else serial
            fast, slow = min(cold, warm), max(cold, warm)
            use_threads = (100 * base > 115 * fast and
                           (n - c) * (base - fast) > width * max(0, slow - base))
            if use_threads:
                # Four bounded waves keep the number of submissions small.
                span = ((n - c + 4 * w - 1) // (4 * w)) * w
                for i in range(c, n, span):
                    _wave(pool, fn, seq, i, min(i + span, n), w, out)
            else:
                out.extend(_run(fn, seq[c:]))
        finally:
            if owner:
                pool.shutdown(wait=True)
        self.last = ThreadStats("threads" if use_threads else "serial-tail", n, head,
                                width, head_ns, cold, serial, warm,
                                2 * width + (n - c if use_threads else 0))
        return out
