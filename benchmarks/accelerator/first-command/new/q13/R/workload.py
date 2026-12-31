"""Estimate toll spending for a recurring freight schedule."""

SOURCE = "sum(leg[2] * leg[3] * (load[2] * day[2] * band[2] + load[3] * day[3] * band[3]) for load in loads for leg in legs if leg[0] == load[0] for band in bands if band[1] <= load[1] for day in days if day[0] == band[0])"


def direct(data):
    loads = data["loads"]
    legs = data["legs"]
    bands = data["bands"]
    days = data["days"]
    return sum(
        leg[2] * leg[3] * (load[2] * day[2] * band[2] + load[3] * day[3] * band[3])
        for load in loads
        for leg in legs if leg[0] == load[0]
        for band in bands if band[1] <= load[1]
        for day in days if day[0] == band[0]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("table size outside the supported range")
    state = seed % 2147483646 + 1

    def draw(stop):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * stop // 2147483647

    # Every route has scheduled loads and toll sections. Concentrate
    # some extra services on the busiest fifth of the routes.
    routes = (n + 3) // 4
    busy = (routes + 4) // 5
    loads, sections = [], []
    for i in range(n):
        if i < 2 * routes:
            route = section_route = i % routes
        else:
            route = draw(busy if draw(3) == 0 else routes)
            section_route = draw(routes)
        limit = (3500, 7500, 12000, 18000, 26000, 32000, 40000, 44000)[draw(8)]
        gross = limit if draw(4) == 0 else limit * (65 + draw(35)) // 100
        loads.append((route, gross, 1 + draw(3), draw(3)))
        sections.append((section_route, i, 2 + draw(54), 1 + int(draw(4) == 0)))

    # Each card includes a base charge and up to three cumulative
    # increases. Rates are whole cents per billed kilometre.
    cards = (n + 3) // 4
    width, extra = divmod(n, cards)
    bands = []
    for card in range(cards):
        thresholds = (
            0,
            (3500, 7500)[draw(2)],
            (12000, 18000)[draw(2)],
            (26000, 32000)[draw(2)],
        )
        for threshold in thresholds[:width + int(card < extra)]:
            regular = 5 + draw(7) if threshold == 0 else 1 + draw(6)
            night = max(0, regular - draw(4))
            bands.append((card, threshold, regular, night))

    # Each card covers consecutive operating days. Weekend schedules
    # have a single daytime wave and fewer overnight departures.
    coverage = [i % cards if i < 2 * cards else draw(cards) for i in range(n)]
    days = []
    for date, card in enumerate(sorted(coverage)):
        weekend = date % 7 >= 5
        daytime = 1 if weekend else 2 + draw(2)
        overnight = draw(2) if weekend else 1 + draw(2)
        days.append((card, date, daytime, overnight))

    return {
        "loads": tuple(loads),
        "legs": tuple(sorted(sections)),
        "bands": tuple(bands),
        "days": tuple(days),
    }
