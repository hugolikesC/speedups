"""Choose one interchangeable synchronous implementation per live request."""

from collections import OrderedDict
from time import perf_counter_ns
from typing import NamedTuple


class PortfolioStats(NamedTuple):
    calls: tuple[int, ...]
    elapsed_ns: tuple[int, ...]
    initial: int
    challenges: int
    switches: int
    slowdowns: int
    evictions: int


class _History:
    __slots__ = ("count", "winner", "estimate", "slow", "due",
                 "last_trial", "next_trial", "challenger")

    def __init__(self, size):
        self.count = self.winner = self.estimate = 0
        self.slow = False
        self.due = [0] * size  # initially holds one duration per implementation
        self.last_trial = self.next_trial = self.challenger = 0


class Portfolio:
    """Learn from elapsed time on real requests. No duplicate evaluations.

    Pass interchangeable functions of one argument. An optional hashable key
    groups requests with similar cost patterns. Use sequentially on one thread.
    Failed calls propagate immediately and do not update duration estimates.
    """

    def __init__(self, methods, *, min_gap=8, gap=32, max_gap=256,
                 max_keys=64, clock=perf_counter_ns):
        self._methods = tuple(methods)
        k = len(self._methods)
        if k < 2 or not all(map(callable, self._methods)):
            raise ValueError("Need at least two callable implementations")
        for n in (min_gap, gap, max_gap, max_keys):
            if type(n) is not int or n < 1:
                raise ValueError("Use positive integers for gaps and capacity")
        if not min_gap <= gap <= max_gap:
            raise ValueError("Expected min_gap <= gap <= max_gap")
        self._min = min_gap
        self._gap = gap * (k - 1)
        self._max = max_gap
        self._capacity = max_keys
        self._clock = clock
        self._running = False
        self._contexts = OrderedDict()
        self._calls = [0] * k
        self._elapsed = [0] * k
        self._initial = self._challenges = self._switches = 0
        self._slowdowns = self._evictions = 0

    @property
    def stats(self):
        return PortfolioStats(tuple(self._calls), tuple(self._elapsed),
                              self._initial, self._challenges, self._switches,
                              self._slowdowns, self._evictions)

    def _delay(self, cost, baseline):
        # A slower trial should be less frequent. The cap permits rediscovery.
        scaled = (self._gap * cost + baseline - 1) // baseline
        return min(self._max, max(self._gap, scaled))

    def _schedule(self, h):
        h.challenger = min((i for i in range(len(h.due)) if i != h.winner),
                           key=h.due.__getitem__)
        h.next_trial = max(h.last_trial + self._min, h.due[h.challenger])

    def _observe(self, h, i, elapsed):
        k = len(self._methods)
        n = h.count
        if n <= k:
            self._initial += 1
            h.due[i] = elapsed
            if n == k:
                h.winner = min(range(k), key=h.due.__getitem__)
                h.estimate = h.due[h.winner]
                for j in range(k):
                    h.due[j] = n + self._delay(h.due[j], h.estimate)
                h.last_trial = n
                self._schedule(h)
        elif i != h.winner:
            self._challenges += 1
            # A challenger must beat the recent estimate by more than one eighth.
            if 8 * elapsed < 7 * h.estimate:
                self._switches += 1
                i, h.winner = h.winner, i
                elapsed, h.estimate = h.estimate, elapsed
            h.slow = False
            h.due[i] = n + self._delay(elapsed, h.estimate)
            h.last_trial = n
            self._schedule(h)
        elif elapsed >= 2 * h.estimate:
            if h.slow:
                # Require two consecutive slow calls before pulling trials forward.
                self._slowdowns += 1
                h.estimate = elapsed
                h.slow = False
                for j in range(k):
                    h.due[j] = min(h.due[j], n + 1)
                self._schedule(h)
            else:
                h.slow = True
        else:
            h.slow = False
            h.estimate = (7 * h.estimate + elapsed + 4) // 8

    def run(self, request, *, key=None):
        """Run one implementation and return its result unchanged."""
        if self._running:
            raise RuntimeError("Implementations cannot reenter the same selector")
        histories = self._contexts
        h = histories.get(key)
        if h is None:
            h = _History(len(self._methods))
        if h.count < len(self._methods):
            i = h.count
        elif h.count + 1 >= h.next_trial:
            i = h.challenger
        else:
            i = h.winner
        method, clock = self._methods[i], self._clock
        self._running = True
        try:
            start = clock()
            answer = method(request)
            elapsed = clock() - start
        finally:
            self._running = False
        if h.count == 0:
            histories[key] = h
            if len(histories) > self._capacity:
                histories.popitem(last=False)
                self._evictions += 1
        elif len(histories) > 1:
            histories.move_to_end(key)
        if elapsed < 1:
            elapsed = 1
        h.count += 1
        self._calls[i] += 1
        self._elapsed[i] += elapsed
        self._observe(h, i, elapsed)
        return answer
