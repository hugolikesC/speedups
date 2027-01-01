"""Ice rink reports during a sequence of group arrivals.

The six offsets in a snapshot are invoice, quote, session forecast,
change fees, skate hire and gate waits. Sales can use 22 booking snapshots.
The rink has 21 timetable snapshots. A revised booking or timetable gets
a different number, even if just one field changes.

Two clubs check quotes and invoices in each wave. The changes desk and
the gate both need the same session forecast. Skate hire checks stock,
and a late coach may ask again about the previous wave's gate wait.
The number of active snapshots varies by shift. This is a synthetic model
with no measured field distribution. No prior answers are assumed.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    active = rng.randint(3, 18)
    bookings = rng.sample(range(0, 128, 6), active + 1)
    timetables = rng.sample(range(0, 126, 6), active)
    requests = []
    previous = None
    while len(requests) < count:
        a, b = rng.sample(bookings, 2)
        slot = rng.choice(timetables)
        # Even with four optional pairs the first wave fits in 17 jobs.
        # Its two distinct clubs and four rink checks give eight keys.
        reports = [
            (a + 1, a), (b + 1, b),
            (slot + 3, slot + 2),
            (slot + 2, slot + 5),
            (slot + 4,),
        ]
        if previous is not None and rng.randrange(3) == 0:
            reports.append((previous + 5,))
        # Other parties may be looking at alternate sessions or prices.
        for _ in range(rng.randrange(5)):
            if rng.randrange(2):
                reports.append((rng.choice(bookings) + 1,))
            else:
                alternate = rng.choice(timetables)
                reports.append((alternate + 3, alternate + 2))
        rng.shuffle(reports)
        for report in reports:
            requests.extend(report)
        previous = slot
    return tuple(requests[:count])
