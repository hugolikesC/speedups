"""Reports requested together at a grocery packer's shift handover.

Each ticket has six report numbers in order, starting at zero. They cover
paper bands, tray samples, line output, cutter feed, tray pads and trolley
travel. The job identifier is six times the ticket number plus the report
number. A revised order gets a different ticket.

Packing and dispatch can both request the same forecast before either sees
an answer. Each desk sends a short burst about one order. Some shifts focus
on one rush order while others have a longer queue of alternatives.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    tickets = rng.sample(range(21), rng.randint(3, 19))
    rush, second, trial = tickets[:3]
    jobs = []

    def request(ticket, reports):
        jobs.extend(6 * ticket + report for report in reports)

    # The material desk, prototype bench and two packing lines report in.
    opening = [(rush, (0, 3)), (trial, (1, 4)), (rush, (2, 5)), (second, (2, 5))]
    rng.shuffle(opening)
    for ticket, reports in opening:
        request(ticket, reports)
    # Dispatch independently checks trolley travel on one of those lines.
    request(rng.choice((rush, second)), (5,))

    focus = rng.randint(1, 5)
    checks = ((0, 3), (1, 4), (2,), (5,), (3, 2), (2, 5), (0, 2, 5))
    while len(jobs) < count:
        ticket = rush if rng.randrange(8) < focus else rng.choice(tickets)
        for _ in range(rng.randint(1, 3)):
            request(ticket, rng.choice(checks))
    return tuple(jobs[:count])
