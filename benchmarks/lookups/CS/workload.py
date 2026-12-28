"""Sparse range reports over a trace of processing times in ticks."""

import random


def cases(seed):
    rng = random.Random(seed)

    def pick(limit):
        # Use the reproducible random() stream for every choice.
        return int(rng.random() * limit)

    n = 14336 + pick(2049)
    onset = n // 4 + pick(n // 8)
    recovery = 3 * n // 4 - pick(n // 8)

    # Single-tick calibration jobs bracket the run.
    times = [1]
    for i in range(1, n - 1):
        times.append(8 + pick(24) if onset <= i < recovery else 1 + pick(10))
    times.append(1)

    # One poll in each group of six asks for a report.
    requests = [()] * 96
    requests[pick(6)] = ((0, n), (onset, recovery), (n, n))
    for group in range(6, 96, 6):
        width = n // 2 + pick(n - n // 2)
        left = pick(n - width + 1)
        windows = [(left, left + width)]
        if pick(3) == 0:
            start = pick(n)
            windows.append((start, min(n, start + 1 + pick(64))))
        requests[group + pick(6)] = tuple(windows)
    return {"sparse-latency-floors": (tuple(times), requests)}


def special(spec):
    return _Latency(spec)


class _Latency:
    __slots__ = ("times",)

    def __init__(self, spec):
        self.times = spec

    def apply(self, request):
        if not request:
            return ()
        times = self.times
        answers = []
        for left, right in request:
            if left == right:
                answers.append((None, None))
                continue
            # Every job takes at least one tick. The first hit settles both fields.
            try:
                first = times.index(1, left, right)
            except ValueError:
                low = min(times[left:right])
                first = times.index(low, left, right)
            answers.append((times[first], first))
        return tuple(answers)
