"""Forecast the next marina appointment and crew time above or below budget."""

from bisect import bisect_left


def _routes(sheet):
    """Link each booking to the first one reachable after the crew returns."""
    starts = [booking[0] for booking in sheet]
    links = []
    differences = []
    for i, (start, budget, actual) in enumerate(sheet):
        j = bisect_left(starts, start + actual, i + 1)
        links.append(j if j < len(starts) else 0)
        differences.append(actual - budget)
    return links, differences


def generate(seed, n, m, horizon):
    """Create independent repeating sheets of booked mooring assistance."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (state * 2862933555777941757 + 3037000493) & mask
        return (state * limit) >> 64

    nxt = []
    cost = []
    openings = []
    arrivals = []
    while len(nxt) < n:
        offset = len(nxt)
        capacity = n - offset
        sheet = []
        swing_percent = 10 + draw(71)
        # Mooring areas use daily, weekend or weekly rosters.
        days = (1, 2, 7)[draw(3)]
        for day in range(days):
            openings.append(offset + len(sheet))
            # One booking per time bin, with quieter hours around lunch.
            waves = (
                (8, 180, 6 + draw(19)),
                (11, 180, 2 + draw(8)),
                (14, 240, 8 + draw(25)),
            )
            for hour, span, slots in waves:
                for slot in range(min(slots, capacity - len(sheet))):
                    left = slot * span // slots
                    right = (slot + 1) * span // slots
                    minute = (day * 24 + hour) * 60 + left + draw(right - left)
                    if hour == 14:
                        arrivals.append(offset + len(sheet))
                    # Offshore moorings and larger boats get longer bookings.
                    budget = 9 * 60
                    if draw(100) < swing_percent:
                        budget += 6 * 60
                    if draw(4) == 0:
                        budget += 4 * 60
                    actual = budget + draw(181) + draw(181) - 180
                    if draw(20) == 0:
                        actual += 60 * (3 + draw(7))
                    sheet.append((minute * 60, budget, actual))
                if len(sheet) == capacity:
                    break
            if len(sheet) == capacity:
                break
        links, differences = _routes(sheet)
        nxt.extend(offset + j for j in links)
        cost.extend(differences)

    queries = []
    lower = horizon // 2
    for i in range(m):
        source = draw(10)
        if source < 3:
            start = openings[draw(len(openings))]
        elif source < 7 and arrivals:
            start = arrivals[draw(len(arrivals))]
        else:
            start = draw(n)
        # A fixed number of draws keeps starts independent of the horizon.
        steps = horizon if i == 0 else lower + draw(horizon - lower + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Replay short dispatches, charging the completed job before moving."""
    answers = []
    for current, steps in queries:
        balance = 0
        for _ in range(steps):
            balance += cost[current]
            current = nxt[current]
        answers.append((current, balance))
    return tuple(answers)
