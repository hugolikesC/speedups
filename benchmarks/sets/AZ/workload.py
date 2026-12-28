"""Track the hottest device in a fleet of whole-degree temperature sensors."""

import random


def cases(seed):
    draw = random.Random(seed).random

    def pick(n):
        return int(draw() * n)

    gateways = 64 + pick(32)
    n = 64 * gateways
    ticks = 72 + pick(24)
    readings = [35 + pick(20) + pick(20) for _ in range(n)]
    # Eight devices under sustained load report more frequently.
    warm = tuple(start + pick(n // 8) for start in range(0, n, n // 8))
    for i in warm:
        readings[i] = 79 + pick(3)
    a, b = warm[0], warm[-1]
    readings[a], readings[b] = 82, 83
    spec = (tuple(readings), 1)

    # A one-degree rise creates a tie, then the rise reverses.
    requests = [(), ((a, 83),), ((a, 82),)]
    while len(requests) < ticks:
        kind = pick(16)
        if kind == 0:
            requests.append(())
            continue
        if kind <= 2:
            start = 64 * pick(gateways)
            ids = dict.fromkeys(range(start, start + 64))
        else:
            ids = dict.fromkeys(pick(n) for _ in range(1 + pick(8)))
        for _ in range(pick(5)):
            ids[warm[pick(8)]] = None

        batch = []
        for i in ids:
            low, high = (79, 84) if i in warm else (35, 74)
            readings[i] = min(high, max(low, readings[i] + pick(3) - 1))
            batch.append((i, readings[i]))
        requests.append(tuple(batch))
    return {"hottest-device": (spec, requests)}


class _Hottest:
    """Exact top one with a dense list of candidates near a recent peak."""

    def __init__(self, initial):
        self.scores = list(initial)
        self.slot = [-1] * len(initial)
        self.near = []
        self._refill()

    def _refill(self):
        # Called only with an empty candidate list and all slots cleared.
        scores = self.scores
        peak = max(scores)
        self.floor = floor = peak - 4
        near, slot = self.near, self.slot
        for i, value in enumerate(scores):
            if value >= floor:
                slot[i] = len(near)
                near.append(i)
        self.reply = (scores.index(peak),)
        return self.reply

    def apply(self, request):
        if not request:
            return self.reply
        scores, near, slot = self.scores, self.near, self.slot
        floor = self.floor
        best = self.reply[0]
        peak = scores[best]
        for i, value in request:
            scores[i] = value
            pos = slot[i]
            if value >= floor:
                if pos == -1:
                    slot[i] = len(near)
                    near.append(i)
                if value > peak or (value == peak and i < best):
                    best, peak = i, value
            elif pos != -1:
                last = near.pop()
                if last != i:
                    near[pos] = last
                    slot[last] = pos
                slot[i] = -1

        # The old winner and the incoming pairs bound all final readings.
        # Only a cooled incumbent can invalidate that bound.
        if scores[best] < peak:
            if not near:
                return self._refill()
            peak = scores[best]
            for i in near:
                value = scores[i]
                if value > peak or (value == peak and i < best):
                    best, peak = i, value

        if best != self.reply[0]:
            self.reply = (best,)
        return self.reply


def special(spec):
    initial, _ = spec
    return _Hottest(initial)
