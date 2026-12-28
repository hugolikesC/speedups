"""One-way ticket quotes for independently priced municipal bus lines."""

from random import Random


def compute(row):
    """Return adult fare, concession fare and party total in cents."""
    kind = row[5]
    adult = row[6]
    if kind:
        if kind == 1:
            intervals = abs(row[2] - row[1])
            extras = (intervals - 1) // row[8]
        else:
            extras = abs(row[4] - row[3])
        adult = min(row[9], adult + extras * row[7])
    reduced = (adult + 9) // 10 * 5
    return adult, reduced, row[10] * adult + row[11] * reduced


def special(rows, requests):
    """Price a whole batch in one pass over unpacked line records."""
    answers = []
    for _, start, end, z0, z1, kind, base, rate, width, limit, full, half in rows:
        adult = base
        if kind:
            units = (abs(end - start) - 1) // width if kind == 1 else abs(z1 - z0)
            adult += units * rate
            if adult > limit:
                adult = limit
        reduced = (adult + 9) // 10 * 5
        answers.append((adult, reduced, full * adult + half * reduced))
    return tuple(answers)


def cases(seed):
    """Generate mixed kiosk quotes and terminal fare charts on one network."""
    rng = Random(seed)

    def draw(bound):
        return int(rng.random() * bound)

    quotes = []
    charts = []
    for department in range(1, 33):
        stops = 14 + draw(11)
        zones = []
        zone = 0
        while len(zones) < stops:
            zones.extend([zone] * (3 + draw(4)))
            zone += 1

        # Flat, stop-stage and zonal tariffs share the same export format.
        kind = draw(3)
        base = 150 + 5 * draw(31)
        rate = 30 + 5 * draw(9) if kind else 0
        width = 3 + draw(4) if kind == 1 else 0
        limit = base + 100 + 5 * draw(31) if kind else base
        tariff = kind, base, rate, width, limit

        for end in range(1, stops):
            charts.append((department, 0, end, 0, zones[end], *tariff, 1, 0))

        # Three commuter lines have frequent trips from the terminus to
        # the central station. Elsewhere both endpoints vary freely.
        commuter = department <= 3
        volume = 64 if commuter else 8 + draw(7)
        for _ in range(volume):
            if commuter and draw(3):
                start, end = 0, stops // 2
            else:
                start = draw(stops)
                end = draw(stops - 1)
                if end >= start:
                    end += 1
            size = 1 if draw(4) else 2 + draw(3)
            half = sum(draw(4) == 0 for _ in range(size))
            quotes.append((department, start, end, zones[start], zones[end],
                           *tariff, size - half, half))

    # Interleave the kiosk submissions without depending on hash order.
    for i in range(len(quotes) - 1, 0, -1):
        j = draw(i + 1)
        quotes[i], quotes[j] = quotes[j], quotes[i]
    return {"ordinary": (tuple(quotes), ()), "adverse": (tuple(charts), ())}
