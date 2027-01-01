"""Morning dispatch reports at a wholesale bakery.

Six consecutive identifiers belong to one version of a dispatch sheet.
In order they request packed mass, tray time in transit, clean tray stock,
route deviations, late packing and crate charges. Revisions use new blocks.

Shops sharing a busy van ask about the same departure. Dock and office
reports also overlap, and a supervisor sometimes rechecks a recent figure.
Each packet starts with fresh sheets. This synthetic model has no measured
field distribution.
"""

from random import Random


def demand(seed, count):
    """Return a prefix of the queries in report arrival order."""
    rng = Random(seed)
    sheets = rng.sample(range(21), rng.randint(12, 21))
    busy = sheets[:rng.randint(2, 5)]
    rush_share = rng.randint(2, 7)  # Tenths of reports focused on busy vans.
    jobs = []

    def report(sheet, checks):
        jobs.extend(6 * sheet + check for check in checks)

    # Two loading bays open. Dispatch reviews the first route and the
    # freight clerk confirms the second load's mass while pricing crates.
    first, second = sheets[:2]
    report(first, (0, 2, 4))
    report(second, (0, 2, 4))
    report(first, (1, 3))
    report(second, (5, 0))

    reports = (
        (0, 2), (2,), (2, 4),     # Tray returns and packing
        (4,), (4, 3), (3,),       # Shop calls about readiness or delays
        (1, 3), (0, 5), (5,),     # Route reviews and freight quotes
    )
    while len(jobs) < count:
        if rng.randrange(6) == 0:
            # Confirm a figure after at least three intervening queries.
            lag = rng.randint(4, min(18, len(jobs)))
            jobs.append(jobs[-lag])
        else:
            pool = busy if rng.randrange(10) < rush_share else sheets
            report(rng.choice(pool), rng.choice(reports))
    return tuple(jobs[:count])
