"""Check range bounds when positional defaults and keyword-only steps mix.

Python binds arguments before building either range. An invalid second step
still raises with an empty first range. A loop target that reuses an argument
reads its original value in the range call and its current value in the body.
"""


def overlaps(end=1902, /, start=1, *, step=3, last=1900, until=-1, stride=-5):
    first = range(start, end, step)
    second = range(last, until, stride)
    if len(second) < len(first):
        first, second = second, first
    return sum(1 for tick in first if tick in second)


def countdown(*, first=1, stop, spacing=3):
    descending = range(stop, -1, -1)
    ascending = range(first, stop, spacing)
    balance = -4
    for tick in descending:
        balance += tick in ascending
    return balance


def suffix(stop=902, *, lower=17):
    all_ticks = range(stop)
    later = range(lower, stop)
    return sum(tick in later for tick in all_ticks)


def inward(last, /, *, first=4, gap=2):
    # Both endpoints are included only when the gap divides their distance.
    forward = range(first, last + 1, gap)
    reverse = range(last, first - 1, -gap)
    return sum(tick in reverse for tick in forward)


def rebound(start=1601, /, stop=-2, *, step=-2, offset=7):
    result = 0
    for start in range(start, stop, step):
        result += (start - offset) ** 2
    return result


def cases():
    return [
        (overlaps, (), {}),
        (overlaps, (), {"stride": -7, "start": 0, "step": 2}),
        (overlaps, (-10, 2026), {"last": -1, "until": 1841, "step": -2, "stride": 3}),
        (overlaps, (8, -1), {"step": 2, "last": 7, "until": -2, "stride": -2}),
        (overlaps, (), {"end": 601}),
        (overlaps, (0,), {"stride": 0}),
        (countdown, (), {"stop": 800}),
        (countdown, (), {"spacing": -4, "stop": 704, "first": 704}),
        (countdown, (), {"first": 2}),
        (countdown, (800,), {"stop": 800}),
        (suffix, (), {"lower": -100}),
        (suffix, (0,), {"lower": 1.0}),
        (inward, (1608,), {"gap": 2}),
        (inward, (1609,), {}),
        (rebound, (), {"offset": -3}),
        (rebound, (-7,), {"stop": 1502, "step": 3}),
    ]
