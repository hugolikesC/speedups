"""Radio reports arriving at a ski area's night grooming desk.

Each of seven sectors has an opening work sheet and up to two revisions.
Six consecutive IDs per sheet mean snow volume, wedge work, lane passes,
circuit time, snow haulage and boundary netting, in that order. Each crew
requests two figures. A supervisor confirming a report asks for one figure
from the sheet originally sent, even if a newer forecast has since arrived.

This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    """Return the first count requests of a fresh shift in arrival order."""
    rng = Random(seed)
    sectors = rng.sample(range(7), rng.randint(4, 7))
    # Snow patrol, ramp builders, groomer drivers and training lane staff.
    crews = ((0, 4), (1, 4), (2, 3), (5, 2))
    revision = [0] * 7
    reports = []
    requests = []

    def report(sector, crew):
        start = 6 * (3 * sector + revision[sector])
        pair = start + crew[0], start + crew[1]
        reports.append(pair)
        requests.extend(pair)

    # Four separate opening assignments, then a delayed dispatch check.
    for sector, crew in zip(sectors, rng.sample(crews, len(crews))):
        report(sector, crew)
    requests.append(rng.choice(rng.choice(reports[:-1])))

    # Wind concentrates work on one sector. Forecast changes and radio
    # confirmations vary in frequency between shifts.
    calls = sectors + [sectors[0]] * rng.randint(1, 5)
    confirmations = rng.randint(1, 4)
    changes = rng.randint(1, 5)
    while len(requests) < count:
        if rng.randrange(10) < confirmations:
            prior = rng.choice(reports[-7:-1])
            requests.append(rng.choice(prior))
        else:
            sector = rng.choice(calls)
            if revision[sector] < 2 and rng.randrange(10) < changes:
                revision[sector] += 1
            report(sector, rng.choice(crews))
    return tuple(requests[:count])
