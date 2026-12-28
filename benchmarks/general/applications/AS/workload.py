"""Rank recurring delivery stops by minutes past their service deadline."""

from random import Random


_NAME = "Delivery exceptions across five dispatch days"
_ROUTES = 64
_STOPS = 40
_ALERT = 15


def _plan(pick):
    forecast = []
    for _ in range(_ROUTES):
        delay = pick(30) - 22
        if pick(12) == 0:
            delay += 15 + pick(26)
        drift = pick(17) - 8
        for j in range(_STOPS):
            minutes = delay + drift * j // _STOPS + pick(11) - 5
            forecast.append(5 * ((minutes + 2) // 5))
    return forecast


def _routes(count, pick):
    pool = list(range(_ROUTES))
    return [pool.pop(pick(len(pool))) for _ in range(count)]


def _revise(scores, routes, start, closing, pick):
    changes = []
    for route in routes:
        correction = pick(23) - 11 if closing else 5 * (pick(7) - 2)
        base = _STOPS * route
        for i in range(base + start, base + _STOPS):
            value = scores[i] + correction + pick(9) - 4
            if not closing:
                value = 5 * ((value + 2) // 5)
            scores[i] = value
            changes.append((i, value))
    return tuple(changes)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    # The board initially shows the previous day's completed deliveries.
    previous = _plan(pick)
    _revise(previous, range(_ROUTES), 0, True, pick)
    batches = []
    for _ in range(5):
        scores = _plan(pick)
        batches.append(tuple(enumerate(scores)))
        batches.append(_revise(scores, _routes(12 + pick(13), pick), 0, False, pick))

        # Only pending stops on routes with a new forecast are revised.
        quiet = pick(5)
        for interval in range(5):
            if interval == quiet:
                batches.append(())
            else:
                start = 6 * (interval + 1) + pick(5)
                routes = _routes(1 + pick(3), pick)
                batches.append(_revise(scores, routes, start, False, pick))

        # Two uploads replace forecasts with completion times for all routes.
        arrival = _routes(_ROUTES, pick)
        split = 27 + pick(11)
        batches.append(_revise(scores, arrival[:split], 0, True, pick))
        batches.append(_revise(scores, arrival[split:], 0, True, pick))

    return {_NAME: (tuple(previous), 24, tuple(batches))}


class _Board:
    __slots__ = ("scores", "k", "top")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.top = None

    def _rebuild(self):
        scores, k = self.scores, self.k
        # The escalation band suffices only if it fills the whole board.
        candidates = []
        if 4 * k <= len(scores):
            candidates = [i for i, value in enumerate(scores) if value >= _ALERT]
        if len(candidates) < k:
            candidates = list(range(len(scores)))
        candidates.sort(key=scores.__getitem__, reverse=True)
        self.top = tuple(candidates[:k])
        return self.top

    def apply(self, batch):
        top = self.top
        if top is not None and not batch:
            return top
        scores = self.scores
        if top is None or 8 * len(batch) >= len(scores) or 4 * self.k > len(scores):
            for i, value in batch:
                scores[i] = value
            return self._rebuild()

        # Compare both versions with the same frozen boundary, including ties.
        last = top[-1]
        cutoff = scores[last]
        incoming = []
        losses = 0
        touched = False
        for i, value in batch:
            old = scores[i]
            if value == old:
                continue
            scores[i] = value
            if old < cutoff and value < cutoff:
                continue
            was_in = old > cutoff or (old == cutoff and i <= last)
            qualifies = value > cutoff or (value == cutoff and i <= last)
            if was_in:
                touched = True
                if not qualifies:
                    losses += 1
            elif qualifies:
                incoming.append(i)

        if losses > len(incoming):
            return self._rebuild()
        if not touched and not incoming:
            return top
        candidates = list(top)
        candidates.extend(incoming)
        candidates.sort()
        candidates.sort(key=scores.__getitem__, reverse=True)
        self.top = tuple(candidates[:self.k])
        return self.top


def special(initial, k):
    return _Board(initial, k)
