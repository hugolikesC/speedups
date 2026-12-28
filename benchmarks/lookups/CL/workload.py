"""Range minima over a synthetic, quantized level meter."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    n = 4096
    levels = []
    level = pick(16)
    while len(levels) < n:
        levels.extend([level] * (3 + pick(7)))
        level = min(15, max(0, level + pick(5) - 2))

    # Idle redraw, then cursor probes including a guaranteed tied minimum.
    requests = [(), ((n - 1, n), (0, 2), (0, 0), (0, 2), (n, n))]
    for _ in range(80):
        columns = 60 + pick(17)
        width = 24 + pick(25)
        start = pick(n - columns * width + 1)
        starts = range(start, start + columns * width, width)
        requests.append(tuple((i, i + width) for i in starts))
    return {"meter-floor": (tuple(levels[:n]), requests)}


class _Meter:
    __slots__ = ("answers", "lower")

    def __init__(self, spec):
        n = len(spec)
        self.answers = tuple(zip(spec, range(n)))
        lower = [n] * n
        j = n
        neighbor = spec[-1]
        for i in range(n - 2, -1, -1):
            level = spec[i]
            # j is the first strictly lower index for i+1. Ties reuse it.
            if level != neighbor:
                if level > neighbor:
                    j = i + 1
                else:
                    while j < n and spec[j] >= level:
                        j = lower[j]
                neighbor = level
            lower[i] = j
        self.lower = tuple(lower)

    def apply(self, request):
        lower, answers = self.lower, self.answers
        result = []
        for i, end in request:
            if i == end:
                result.append((None, None))
                continue
            while (j := lower[i]) < end:
                i = j
            result.append(answers[i])
        return tuple(result)


def special(spec):
    return _Meter(spec)
