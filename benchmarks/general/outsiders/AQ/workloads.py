"""Reduce ordered 12-bit grayscale palettes under a maximum error budget."""

from bisect import bisect_right
from random import Random


def label():
    return (
        "Preview a diagram palette while adjusting grayscale tolerance",
        "Apply mixed export presets to a grayscale reference ramp",
    )


def _graph(levels):
    """An edge replaces the contiguous range [start, end) by one gray."""
    n = len(levels)
    return tuple(
        tuple((end, (levels[end - 1] - levels[start] + 1) // 2)
              for end in range(n, start, -1))
        for start in range(n + 1)
    )


def cases(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    # Four families of related fills and strokes, plus black and white.
    palette = [0]
    for band in range(4):
        tone = band * 1024 + 80 + pick(440)
        for _ in range(5 + pick(3)):
            tone += 8 + pick(47)
            palette.append(tone)
    palette.append(4095)

    # First inspect a coarse reduction, then move back and fine tune.
    points = (18 + pick(23), 150 + pick(90), 30 + pick(43), 85 + pick(46))
    preview = [points[0]]
    for start, end in zip(points, points[1:]):
        ticks = 12 + pick(6)
        preview.extend(start + (end - start) * i // ticks
                       for i in range(1, ticks + 1))

    # The same reference strip is requested by jobs with different presets.
    n = 28 + pick(5)
    ramp = [0]
    for i in range(1, n - 1):
        ramp.append(4095 * i // (n - 1) + pick(19) - 9)
    ramp.append(4095)
    presets = (0, 16, 32, 64, 96, 128, 192, 256, 384, 512)
    queue = tuple(presets[pick(len(presets))] for _ in range(44 + pick(9)))

    return {
        'ordinary': ('route', _graph(palette), tuple(preview)),
        'adverse': ('route', _graph(ramp), queue),
    }


def special(payload):
    """Greedy longest feasible group on the complete palette graph."""
    operation, graph, limits = payload
    if operation != 'route':
        raise ValueError(operation)
    n = len(graph) - 1
    # Every group length from 1 through n-start appears in this order.
    costs = tuple(tuple(fee for _, fee in reversed(row)) for row in graph)
    memo = {}
    answers = []
    for limit in limits:
        path = memo.get(limit)
        if path is None:
            cuts = [0]
            start = 0
            while start < n:
                length = bisect_right(costs[start], limit)
                if not length:
                    raise ValueError('missing zero-cost singleton')
                start += length
                cuts.append(start)
            path = memo[limit] = tuple(cuts)
        answers.append(path)
    return tuple(answers)
