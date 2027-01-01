"""Planning reports from a touring orchestra, in arrival order.

Each venue has six consecutive jobs for packing, carrying distance, unloading,
cart routes, case storage and recording cables. At handover both dock and
stage crews ask about the same unloading schedule. The advance team checks
different halls and occasionally a supervisor reopens an earlier question.
All reports concern fixed plans within this packet. No prior answers are used.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    # Use the 21 complete venue plans in a shuffled tour order.
    venues = list(range(0, 126, 6))
    rng.shuffle(venues)
    here, upcoming = venues[:2]
    handover = [
        (here + 2, here + 3),          # dock crew
        (here + 2, here + 4),          # receiving crew
        (here + 5,),                   # sound crew
        (upcoming, upcoming + 4),      # case preparation
        (upcoming + 1, upcoming + 3),  # stage layout
    ]
    rng.shuffle(handover)
    jobs = [job for report in handover for job in report]

    # A detailed review spends more reports on one hall before moving on.
    reports_per_stop = rng.randint(3, 12)
    onsite = ((2, 3), (2, 4), (1, 3), (4,), (5,))
    advance = ((0, 4), (1, 3), (1, 5), (0,), (5,))
    stop = 0
    while len(jobs) < count:
        if rng.randrange(7) == 0:
            delay = rng.randint(4, min(24, len(jobs)))
            jobs.append(jobs[-delay])
            continue
        if rng.randrange(reports_per_stop) == 0 and stop + 2 < len(venues):
            stop += 1
        if rng.randrange(5) < 3:
            venue = venues[stop]
            report = rng.choice(onsite)
        else:
            venue = rng.choice(venues[stop + 1:stop + 4])
            report = rng.choice(advance)
        jobs.extend(venue + job for job in report)
    return tuple(jobs[:count])
