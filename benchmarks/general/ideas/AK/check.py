"""Independent checks of all replies, work bounds, and the partition comparator."""

from itertools import product
from operator import add

from experiment import CAP, MIN_SHARED, applications, coalesce, compare, queues


def optimum(queue):
    """Offline minimum union visits, used only for verification."""
    costs = [0]
    for stop in range(1, len(queue) + 1):
        rows, lo, hi = queue[stop - 1]
        best = costs[-1] + hi - lo
        for start in range(max(0, stop - CAP), stop - 1):
            part = queue[start:stop]
            if not all(source is rows for source, _, _ in part):
                continue
            lows = [a for _, a, _ in part]
            highs = [b for _, _, b in part]
            if min(highs) - max(lows) >= MIN_SHARED:
                best = min(best, costs[start] + max(highs) - min(lows))
        costs.append(best)
    return costs[-1]


def symbol(x):
    return bytes((x,))


def check_order(queue):
    base, work = compare(queue, symbol, add)
    wanted = [rows[a:b] if a != b else None for rows, a, b in queue]
    assert list(coalesce(queue, symbol, add)) == wanted
    assert base.lifts == sum(b - a for _, a, b in queue)
    assert base.joins == sum(max(0, b - a - 1) for _, a, b in queue)
    best = optimum(queue)
    assert best <= work.lifts <= 2 * best
    return work


def check_partitions():
    a = bytes(range(128))
    b = a[::-1]
    choices = [(a, 0, 0), (a, 0, 31), (a, 0, 32), (a, 0, 64),
               (a, 32, 64), (a, 8, 55), (b, 8, 55)]
    for queue in product(choices, repeat=4):
        check_order(queue)
    check_order([])
    long_run = [(a, i % 12, 128 - i % 9) for i in range(2 * CAP + 1)]
    work = check_order(long_run)
    assert work.groups == 2 and work.grouped == 2 * CAP and work.starts == 3
    check_order(long_run[::-1] + choices + long_run)
    assert list(coalesce(long_run, lambda _: None, lambda x, y: None)) == [None] * len(long_run)
    print("exhaustive four-request queues", len(choices) ** 4)


def check_apps():
    for kind, (rows, lift, join) in enumerate(applications()):
        for name, queue in queues(rows):
            _, work = compare(queue, lift, join)
            best = optimum(queue)
            assert best <= work.lifts <= 2 * best
            if name == "bridge":
                assert (work.lifts, best) == (2016, 1056)
            replies = list(coalesce(queue, lift, join))
            assert len(replies) == len(queue)
            for (source, lo, hi), (a, b) in zip(queue, replies):
                part = source[lo:hi]
                if kind == 0:
                    assert (a, b) == (max(map(abs, part)), sum(x*x for x in part))
                elif kind == 1:
                    for start in (0, 500, 2000):
                        clock = start
                        for duration, ready in part:
                            clock = max(clock, ready) + duration
                        assert max(start + a, b) == clock
                else:
                    for initial in (0, 85, 255):
                        pixels = initial
                        for mask, bits in part:
                            pixels = (pixels & ~mask) | (bits & mask)
                        assert (initial & ~a) | b == pixels


if __name__ == "__main__":
    check_partitions()
    check_apps()
    print("OK")
