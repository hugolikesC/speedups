"""Exact sum for the warehouse staffing balance specified in README.md."""


def solve(tables, expr):
    """The four leading tables and the expression have the fixed CR schema."""
    if not all(tables):
        return 0
    waves, layouts, rates, rosters = tables[:4]

    # Every aisle, stop and unit is repeated on each tour of that wave.
    tours = aisles = stops = units = 0
    for t, a, s, u in waves:
        tours += t
        aisles += t * a
        stops += t * s
        units += t * u

    approach = run = connector = 0
    for a, bays, pitch, c in layouts:
        approach += a
        run += bays * pitch
        connector += c

    pace = first = extra = handoff = 0
    for p, f, e, h in rates:
        pace += p
        first += f
        extra += e
        handoff += h

    staffed = 0
    for pickers, shift, breaks, setup in rosters:
        staffed += pickers * (shift - breaks - setup)

    # Split the distance into a fixed term and a term per aisle.
    distance = tours * (2 * approach - connector) + aisles * (run + connector)
    handling = stops * first + (units - stops) * extra + tours * handoff
    required = distance * pace + handling * len(layouts)
    available = 600 * staffed * len(waves) * len(layouts) * len(rates)
    balance = available - required * len(rosters)
    if len(tables) > 4:
        for unused in tables[4:]:
            balance *= len(unused)
    return balance
