"""Select color checkpoints on a press run or a calibration strip."""

from bisect import bisect_left
from random import Random


def label():
    return ("Print run color drift under several job tolerances",
            "Calibration strip with a sweep of fine color tolerances")


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    # At each ink adjustment the press returns near the reference color.
    readings = []
    for _ in range(5):
        a, b = pick(31) - 15, pick(31) - 15
        da, db = pick(9) - 4, pick(9) - 4
        for _ in range(15 + pick(8)):
            readings.append((a + pick(11) - 5, b + pick(11) - 5))
            a += da + pick(5) - 2
            b += db + pick(5) - 2
    profiles = tuple((10 * (1 + pick(12))) ** 2 for _ in range(48))

    # A calibration strip deliberately varies the ink mix between swatches.
    strip = []
    a, b = -600, 0
    for direction in (1, -1, 1, -1):
        for _ in range(24):
            strip.append((a, b))
            a += 2 + pick(21)
            b += direction * pick(16) + pick(11) - 5
    sweep = tuple((5 + 3 * i + pick(3)) ** 2 for i in range(48))

    return {"ordinary": ("trail", tuple(readings), profiles),
            "adverse": ("trail", tuple(strip), sweep)}


def special(payload):
    """Share each prefix until two tolerance settings disagree."""
    kind, colors, queries = payload
    if kind != "trail":
        raise ValueError(kind)
    if not queries:
        return ()
    last = len(colors) - 1
    if last <= 0:
        return (tuple(range(len(colors))),) * len(queries)

    limits = sorted(set(queries))
    answers = {}
    # Each task owns its list of accepted indices and a range of limits.
    pending = [(1, 0, len(limits), [0])]
    while pending:
        start, lo, hi, kept = pending.pop()
        a, b = colors[kept[-1]]
        smallest, largest = limits[lo], limits[hi - 1]
        for i in range(start, last):
            x, y = colors[i]
            da, db = x - a, y - b
            d = da * da + db * db
            if d <= smallest:
                continue
            if d <= largest:
                # At equality the point is skipped. Save that branch first.
                mid = bisect_left(limits, d, lo + 1, hi)
                pending.append((i + 1, mid, hi, kept.copy()))
                hi = mid
                largest = limits[hi - 1]
            kept.append(i)
            a, b = x, y
        kept.append(last)
        answer = tuple(kept)
        for j in range(lo, hi):
            answers[limits[j]] = answer
    return tuple(map(answers.__getitem__, queries))
