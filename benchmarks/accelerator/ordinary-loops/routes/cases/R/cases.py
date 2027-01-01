"""Check how two timetables bind arguments and reject invalid step sizes.

A zero step fails when its range is built, even for an empty timetable.
The optional follow-up only builds its second range after a first visit
is possible. The delayed schedule compares times after a transfer.
"""


def shared(start, stop, step, last, cutoff, stride):
    first = range(start, stop, step)
    second = range(last, cutoff, stride)
    return sum(tick in second for tick in first)


def regular(stop=1201, step=2, start=0, *, stride=6, offset=4):
    first = range(start, stop, step)
    second = range(offset, stop, stride)
    return sum(1 for tick in first if tick in second)


def countdown(last, cutoff, /, step=-2, *, end, stride=3):
    first = range(last, cutoff, step)
    second = range(0, end, stride)
    if len(first) > len(second):
        first, second = second, first
    return sum(tick in second for tick in first)


def followup(end, step=1, stride=0):
    first = range(0, end, step)
    if not first:
        return 0
    second = range(0, end, stride)
    return sum(tick in second for tick in first)


def delayed(end, step=2, *, lag=1, stride=4):
    first = range(0, end, step)
    second = range(1, end, stride)
    return sum(tick + lag in second for tick in first)


def staggered(end, step=0, stride=3):
    first = range(0, end, step)
    second = range(1, end, stride)
    return sum(1 for tick in first if tick in second)


def cases():
    return (
        (shared, (1, 1501, 3, 1498, -1, -5), {}),
        (shared, (), dict(stride=-5, cutoff=-1, stop=1501, step=3, last=1498, start=1)),
        (shared, (1, 1501), dict(last=1498, step=3, stride=-5, cutoff=-1)),
        (shared, (1500, -1, -3, -2, 1500, 7), {}),
        (shared, (3, 3, 0, 2, 2, -1), {}),
        (shared, (4, 4, 1, 0, 0), dict(stride=0)),
        (shared, (0, 900, 0, 900, 0, 0), {}),
        (shared, (0, 900, 0, None, 0, -1), {}),
        (shared, (0, 900, 2.0, 900, 0, 0), {}),
        (shared, (0, 900, 2, 900, 0), {}),
        (shared, (0, 900, 2, 900, 0, -1), dict(step=0)),
        (regular, (), {}),
        (regular, (), dict(stride=2, offset=1)),
        (regular, (1500,), dict(offset=3, step=3, stride=9)),
        (regular, (-1000, -2), dict(stride=-4, offset=-2)),
        (regular, (800,), dict(step=True, offset=False)),
        (regular, (), dict(step=False)),
        (regular, (0,), dict(stride=0)),
        (regular, (), dict(step=0.0)),
        (regular, (), dict(stride="6")),
        (regular, (900, 0), dict(step=2)),
        (regular, (900, 2, 0, 6), {}),
        (regular, (), dict(period=0)),
        (countdown, (1200, 0), dict(end=1201)),
        (countdown, (999, -1), dict(stride=1, end=1000)),
        (countdown, (1100, 0), dict(end=0, stride=-3)),
        (countdown, (0, 0), dict(end=30, stride=0)),
        (countdown, (900, -1, 0), dict(end=1000)),
        (countdown, (900, -1), {}),
        (countdown, (), dict(last=900, cutoff=-1, end=1000)),
        (followup, (0,), {}),
        (followup, (900,), {}),
        (followup, (900,), dict(stride=7)),
        (followup, (), dict(end=10, step=-1, stride=None)),
        (followup, (0, 0), dict(stride=1)),
        (delayed, (1024,), {}),
        (delayed, (1024,), dict(lag=0)),
        (delayed, (), dict(lag=-3, end=1501, stride=6)),
        (delayed, (0,), dict(stride=0)),
        (delayed, (0,), dict(lag=None)),
        (delayed, (3,), dict(lag=None)),
        (staggered, (0,), {}),
        (staggered, (1200,), {}),
        (staggered, (1200,), dict(step=2)),
        (staggered, (1200, 2), dict(stride=0)),
        (staggered, (), dict(stride=4, end=1200, step=3)),
        (staggered, (1200,), dict(steps=2)),
    )
