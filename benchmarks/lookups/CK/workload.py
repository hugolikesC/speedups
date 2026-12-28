"""Rolling temperature lows from a station with five-minute observations."""

import random


_DAY = 288
_SHIFT = 72


def _temperatures(rng, size):
    # Half-degree steps, converted to tenths of a degree Celsius at the end.
    readings = []
    low = int(rng.random() * 17) - 10
    while len(readings) < size:
        high = 14 + int(rng.random() * 15)
        tomorrow = int(rng.random() * 17) - 10
        for t in range(min(_DAY, size - len(readings))):
            if t < 120:
                value = low + (high - low) * t // 120
            else:
                value = high - (high - tomorrow) * (t - 120) // 168
            if t % 6 == 0:
                offset = int(rng.random() * 5) - 2
            readings.append(5 * (value + offset))
        low = tomorrow
    return tuple(readings)


def cases(seed):
    rng = random.Random(seed)
    count = 72 + int(rng.random() * 21)
    history = 2 * _DAY
    spec = _temperatures(rng, history + count * _SHIFT)
    idle = 1 + int(rng.random() * (count - 2))
    requests = []
    for shift in range(count):
        if shift == idle:
            requests.append(())
            continue
        start = history + shift * _SHIFT
        widths = (12, 72, 288, 576)
        if rng.random() < 0.5:
            widths = (12, 72, 144, 288, 576)
        batch = []
        for end in range(start + 6, start + _SHIFT + 1, 6):
            batch.extend((end - width, end) for width in widths)
            batch.append((end - end % _DAY, end))
        if rng.random() < 0.5:
            batch.append(batch[int(rng.random() * len(batch))])
        requests.append(tuple(batch))
    return {"rolling-weather-lows": (spec, requests)}


class _Lows:
    __slots__ = ("_spec", "_prefix", "_levels")

    def __init__(self, spec):
        # Only the left endpoint and strict falls can be first minima.
        falls = []
        prefix = []
        previous = spec[0]
        for i, value in enumerate(spec):
            if value < previous:
                falls.append((value, i))
            prefix.append(len(falls))
            previous = value

        # Level k >= 1 covers 2**(k-1) consecutive falls at each start.
        levels = [None]
        row = falls
        width = 1
        while row:
            levels.append((width, row))
            row = [a if a <= b else b for a, b in zip(row, row[width:])]
            width *= 2
        self._spec = spec
        self._prefix = prefix
        self._levels = levels

    def apply(self, request):
        spec, prefix, levels = self._spec, self._prefix, self._levels
        answers = []
        for left, right in request:
            if left == right:
                answers.append((None, None))
                continue
            lo, hi = prefix[left], prefix[right - 1]
            if lo < hi:
                width, row = levels[(hi - lo).bit_length()]
                a, b = row[lo], row[hi - width]
                best = a if a <= b else b
                if best[0] < spec[left]:
                    answers.append(best)
                    continue
            answers.append((spec[left], left))
        return tuple(answers)


def special(spec):
    return _Lows(spec)
