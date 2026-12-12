"""Force every scheduling branch and check order, call counts and exceptions."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier, Event, Lock, get_ident

import bench
import threadmap
from threadmap import ThreadMap, _wave


@contextmanager
def timing(*durations):
    """Inject only the trigger timings. Worker execution is real."""
    ticks = [0]
    for d in durations:
        ticks.append(ticks[-1] + d)
    original = threadmap.clock
    threadmap.clock = iter(ticks).__next__
    try:
        yield
    finally:
        threadmap.clock = original


def require(pred, message):
    if not pred:
        raise AssertionError(message)


class Failure(Exception):
    pass


def successful():
    cases = 0
    sizes = list(range(132)) + [159, 160, 161, 255, 256, 257, 512, 1025, 4079]
    modes = {"direct": (1, 0, 1),
             "serial-tail": (4_000_000, 0, 3_000_000, 1_000_000, 2_000_000),
             "threads": (4_000_000, 0, 500_000, 4_000_000, 300_000)}
    seen = set()
    for w in (1, 2, 3, 4, 8):
        with ThreadPoolExecutor(max_workers=w) as pool:
            for n in sizes:
                for requested, times in modes.items():
                    calls = []
                    lock = Lock()

                    def job(i):
                        with lock:
                            calls.append(i)
                        return -i - 4

                    op = ThreadMap(job, workers=w, executor=pool)
                    with timing(*times):
                        out = op(iter(range(n)))
                    route = "direct" if w == 1 or n < max(32, 12*w+4) else requested
                    require(op.last.policy == route, (w, n, requested, op.last))
                    require(sorted(calls) == list(range(n)), ("calls", n, calls))
                    require(out == [-i - 4 for i in range(n)], ("answers", n, out))
                    require(op.last.wave_jobs <= n, op.last)
                    seen.add(op.last.policy)
                    cases += 1
    require(seen == set(modes), seen)
    with timing(1, 0, 8_000_000, 0, 1_000_000, 3_000_000, 1_000_000):
        op = ThreadMap(lambda x: [x])
        answers = op([7] * 160)
        require(op.last.head == 40 and op.last.policy == "threads", op.last)
        require(len({id(x) for x in answers}) == 160, "equal inputs were shared")
    return cases


# For 160 jobs these stamps force 4 head jobs, two 12-job threaded
# probes separated by 12 serial jobs, and four 30-job tail waves.
THREADS = (400_000, 0, 800_000, 1_200_000, 600_000)


def failures():
    n = 160
    boundaries = (4, 16, 28, 40, 70, 100, 130, 160)
    with ThreadPoolExecutor(max_workers=1) as pool:
        for bad in range(n):
            calls = Counter()
            lock = Lock()

            def job(i):
                with lock:
                    calls[i] += 1
                if i == bad:
                    raise Failure(i)
                return i

            op = ThreadMap(job, executor=pool)
            with timing(*THREADS):
                try:
                    op(list(range(n)))
                except Failure as exc:
                    require(exc.args == (bad,), exc)
                else:
                    raise AssertionError(("missing failure", bad))
            require(op.last is None, "failed operation recorded as a success")
            require(all(calls[i] == 1 for i in range(bad+1)), (bad, calls))
            require(max(calls.values()) == 1 and len(calls) <= n, calls)
            require(max(calls) < next(x for x in boundaries if x > bad), (bad, calls))
        require(pool.submit(abs, -3).result() == 3, "external pool was closed")

    # A later chunk fails first in real time. The caller still reports the
    # earlier position after draining the outstanding worker.
    signalled = Event()

    def both(i):
        if i == 11:
            signalled.set()
            raise Failure(11)
        if i == 6:
            require(signalled.wait(5), "later chunk did not start")
            raise Failure(6)
        return i

    with timing(*THREADS):
        try:
            ThreadMap(both)(range(n))
        except Failure as exc:
            require(exc.args == (6,), exc)
        else:
            raise AssertionError("lost first exception")


def stop_failures():
    """Reject callback StopIteration on every route without any double calls."""
    scenarios = [
        ("tiny", 8, 2, ()),
        ("one-worker", 160, 1, ()),
        ("cheap", 160, 2, (1, 0, 1)),
        ("serial-tail", 160, 2, (400_000, 0, 1_750_000, 1_200_000, 1_500_000)),
        ("threads", 160, 2, THREADS),
        ("recheck", 160, 2, (1, 0, 8_000_000, 0, 1_000_000, 3_000_000, 1_000_000)),
    ]
    cases = 0

    def exercise(label, n, invoke):
        nonlocal cases
        data = list(range(n))
        for bad in data:
            calls = Counter()
            lock = Lock()

            def stop(i):
                with lock:
                    calls[i] += 1
                if i == bad:
                    raise StopIteration(i)
                return -i

            try:
                invoke(stop, data)
            except RuntimeError as exc:
                require("StopIteration" in str(exc), (label, bad, exc))
            else:
                raise AssertionError(("silently truncated", label, bad))
            require(all(calls[i] == 1 for i in range(bad+1)), (label, bad, calls))
            require(max(calls.values()) == 1 and len(calls) <= n, (label, bad, calls))
            cases += 1

    with ThreadPoolExecutor(max_workers=2) as pool:
        for label, n, w, times in scenarios:
            def invoke(fn, data):
                op = ThreadMap(fn, workers=w, executor=pool)
                op(())
                prior = op.last
                try:
                    with timing(*times):
                        op(data)
                finally:
                    require(op.last is prior, ("bad statistics", label))

            exercise(label, n, invoke)

        # The controls must detect the same errors, including chunk-local
        # truncation that might otherwise go unnoticed in a joined result.
        exercise("direct-control", 32, bench._run)
        exercise("fixed-control", 32, lambda f, s: bench.fixed(pool, f, s, 2))
        exercise("chunked-control", 32, lambda f, s: bench.fixed(pool, f, s, 8))
        exercise("caller-control", 32, lambda f, s: bench.caller(pool, f, s, 2))
    exercise("fixed-cold", 8, lambda f, s: bench.cold_fixed(f, s, 2))
    exercise("chunked-cold", 8, lambda f, s: bench.cold_fixed(f, s, 2, 4))
    exercise("caller-cold", 8, lambda f, s: bench.cold_caller(f, s, 2))
    exercise("reference", 8, lambda f, s: bench.measure("test", f, s, 2, 1, None))

    # Returning a StopIteration object as data remains valid.
    value = StopIteration("data")
    with timing(*THREADS):
        values = ThreadMap(lambda i: value)(range(160))
    require(len(values) == 160 and all(x is value for x in values), "lost returned objects")
    return cases


def concurrent():
    for w in (2, 3, 4, 8):
        gate = Barrier(w)
        threads = set()
        lock = Lock()

        def meet(i):
            if i % 4 == 0:
                with lock:
                    threads.add(get_ident())
                gate.wait(5)
            return i * 2

        out = []
        seq = list(range(4*w))
        with ThreadPoolExecutor(max_workers=w-1) as pool:
            _wave(pool, meet, seq, 0, len(seq), w, out)
        require(len(threads) == w and out == [x*2 for x in seq], (threads, out))
    for invalid in (0, -1, 9, 1.5, True):
        try:
            ThreadMap(abs, workers=invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(("accepted invalid workers", invalid))


if __name__ == "__main__":
    checked = successful()
    failures()
    stops = stop_failures()
    concurrent()
    print(f"ok: {checked} scheduling cases, 160 single faults, ordered concurrent faults,"
          f" {stops} StopIteration cases, disjoint jobs and bounded workers")
