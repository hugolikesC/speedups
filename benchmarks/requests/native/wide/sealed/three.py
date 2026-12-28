"""Reconcile electricity readings from branch meters and endpoint estimates."""
from random import Random

LEAVES = 4096
METERS = 2 * LEAVES - 1


def compute(q, read, ask):
    measured = read(q)
    if measured is not None:
        return measured
    if q < LEAVES:
        return read(METERS + q)
    first = 2 * (q - LEAVES)
    left = ask(first)
    if left is None:
        return None
    right = ask(first + 1)
    return None if right is None else left + right


class _Meters:
    def __init__(self, initial):
        self.data = list(initial)
        self.cache = [...] * METERS

    def _get(self, q):
        cache = self.cache
        answer = cache[q]
        if answer is ...:
            answer = self.data[q]
            if answer is None:
                if q < LEAVES:
                    answer = self.data[METERS + q]
                else:
                    child = (q - LEAVES) << 1
                    a = self._get(child)
                    if a is not None:
                        b = self._get(child + 1)
                        if b is not None:
                            answer = a + b
            cache[q] = answer
        return answer

    def apply(self, edits, requests):
        data, cache = self.data, self.cache
        for i, value in edits.items():
            if data[i] == value:
                continue
            data[i] = value
            q = i
            if i >= METERS:
                q -= METERS
                if data[q] is not None:
                    continue
            # A branch reading replaces its descendants' sum. Cache misses also
            # stop ascent because no cached calculation can depend on a miss.
            while cache[q] is not ...:
                cache[q] = ...
                q = LEAVES + (q >> 1)
                if q == METERS or data[q] is not None:
                    break
        return tuple(cache[q] if cache[q] is not ... else self._get(q) for q in requests)


def special(initial, count, compute):
    return _Meters(initial)


def cases(seed: int):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def measurement(level=0):
        return (200 + pick(1300)) << level

    def circuit(district, level, position=0):
        first = 2 * LEAVES - ((2 * LEAVES) >> level)
        return first + district * (128 >> level) + position

    data = [measurement() if pick(10) else None for _ in range(LEAVES)]
    for level in range(1, 13):
        for _ in range(LEAVES >> level):
            data.append(measurement(level) if level < 8 and not pick(20) else None)
    data.extend(measurement() if pick(100) else None for _ in range(LEAVES))

    frames = []
    offset = pick(32)
    for t in range(112):
        district = (offset + t // 3) % 32
        edits = {}
        for _ in range(3 + pick(18)):
            q = district * 128 + pick(128) if pick(3) else pick(LEAVES)
            if pick(4):
                edits[q] = measurement() if pick(7) else None
            else:
                edits[METERS + q] = measurement() if pick(5) else None
        if t % 14 == 5:
            # A delayed import replaces a whole district's endpoint readings.
            for q in range(128 * district, 128 * district + 128):
                edits[q] = measurement()
        level = 2 + pick(6)
        branch = circuit(district, level, pick(128 >> level))
        edits[branch] = measurement(level) if pick(2) else None
        page = [circuit(district, k, row) for k in range(7, 2, -1)
                for row in range(128 >> k)]
        page.extend(128 * district + pick(128) for _ in range(12))
        page.append(branch)
        if t % 32 == 0:
            page.extend(circuit(i, 7) for i in range(32))
            page.append(METERS - 1)
        frames.append((edits, () if t % 21 == 7 else tuple(page)))
    return {"meter-reconciliation": (tuple(data), METERS, compute, frames)}
