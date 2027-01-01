"""Count minutes when two exhibition tours need the same booth.

Public and press tours start at booth zero and visit the same booths
in order, wrapping back to the first. Each tour has a fixed number of
minutes per visit and moves on the minute boundary. A shared booth needs
a second presenter. Count only the first n minutes, even if a visit ends
later. Equal visit lengths require two presenters for the entire period.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    public_minutes = rng.choice((5, 8, 10, 12, 15))
    press_minutes = rng.choice((6, 8, 10, 15, 20))
    booths = rng.randint(3, 16)
    return n, public_minutes, press_minutes, booths


def total(n, public_minutes, press_minutes, booths):
    return sum(
        (minute // public_minutes) % booths == (minute // press_minutes) % booths
        for minute in range(n)
    )


def check(n, public_minutes, press_minutes, booths):
    # Between successive departures neither tour changes booths.
    public = press = now = shared = 0
    public_end = public_minutes
    press_end = press_minutes
    while now < n:
        end = min(public_end, press_end, n)
        if public == press:
            shared += end - now
        if end == public_end:
            public += 1
            if public == booths:
                public = 0
            public_end += public_minutes
        if end == press_end:
            press += 1
            if press == booths:
                press = 0
            press_end += press_minutes
        now = end
    return shared
