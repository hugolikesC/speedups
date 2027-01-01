"""How many evenings do the choir and brass ensemble both book the concert hall?

Each rehearsal occupies one evening. Days are numbered from the start of
planning. The two series start during the first week, recur at fixed gaps
in days and can differ in length by up to a quarter of the longer series.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    choir_start = rng.randrange(7)
    brass_start = rng.randrange(7)
    gaps = [days for days in (1, 2, 3, 4, 7) if 6 + n * days <= 10**7]
    if not gaps:
        # For extended calendars only n itself can serve as a large bound.
        # Both groups rehearse daily until the same closing day.
        return choir_start, n, 1, brass_start, n, 1

    choir_gap = rng.choice(gaps)
    brass_gap = rng.choice(gaps)
    shorter = n - rng.randint(1, n // 4) if n >= 4 else n
    if rng.randrange(2):
        choir_count, brass_count = n, shorter
    else:
        choir_count, brass_count = shorter, n
    choir_stop = choir_start + choir_count * choir_gap
    brass_stop = brass_start + brass_count * brass_gap
    return choir_start, choir_stop, choir_gap, brass_start, brass_stop, brass_gap


def total(choir_start, choir_stop, choir_gap, brass_start, brass_stop, brass_gap):
    choir = range(choir_start, choir_stop, choir_gap)
    brass = range(brass_start, brass_stop, brass_gap)
    if len(choir) > len(brass):
        choir, brass = brass, choir
    return sum(1 for evening in choir if evening in brass)


def check(choir_start, choir_stop, choir_gap, brass_start, brass_stop, brass_gap):
    # Merge the calendars in date order, consuming a shared date on both.
    choir_day = choir_start
    brass_day = brass_start
    conflicts = 0
    while choir_day < choir_stop and brass_day < brass_stop:
        if choir_day < brass_day:
            choir_day += choir_gap
        elif brass_day < choir_day:
            brass_day += brass_gap
        else:
            conflicts += 1
            choir_day += choir_gap
            brass_day += brass_gap
    return conflicts
