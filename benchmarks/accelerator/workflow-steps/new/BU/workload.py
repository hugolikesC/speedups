"""Forecast engine time as ferries rotate between daily assignments."""


def generate(seed, n, m, horizon):
    """Return a repeating timetable and review windows for individual ferries."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid timetable size or review window")

    # Fixed integer draws keep the schedule reproducible across interpreters.
    state = seed + 1

    def choose(count):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) % (1 << 64)
        return (state * count) >> 64

    # One-way sailing minutes and scheduled round trips on a weekday.
    services = ((20, 11), (25, 9), (30, 8), (38, 6), (45, 5),
                (60, 4), (75, 3), (90, 3), (110, 2))
    boards = []
    nxt, cost = [], []
    while len(nxt) < n:
        base = len(nxt)
        remaining = n - base
        if remaining < 14:
            # A relief ferry can run a shorter roster on its own.
            days, slots = remaining, 1
        else:
            days = 7 * (1 + choose(min(4, remaining // 14)))
            slots = 2 + choose(min(12, remaining // days) - 1)
        boards.append((base, days, slots))
        routes = []
        for _ in range(slots):
            minutes, trips = services[choose(len(services))]
            weekend = 1 if choose(2) else -1
            routes.append((minutes, trips, weekend))

        first_spare = choose(slots)
        for day in range(days):
            today = len(nxt)
            tomorrow = base + ((day + 1) % days) * slots
            weekday = day % 7
            spare = -1
            if slots >= 3 and weekday == 2:
                spare = (first_spare + day // 7) % slots
            busiest, longest = 0, -1
            for slot, (minutes, trips, weekend) in enumerate(routes):
                round_trips = trips + weekend if weekday >= 5 else trips
                seconds = 0 if slot == spare else 120 * minutes * round_trips
                cost.append(seconds - 28800)
                if seconds > longest:
                    longest = seconds
                    busiest = slot
                # All duties return to the home port before reassignment.
                after = (slot + 1) % slots if weekday == 6 else slot
                nxt.append(tomorrow + after)

            if spare >= 0:
                # After standby, relieve the ferry with the longest duty.
                a, b = today + spare, today + busiest
                nxt[a], nxt[b] = nxt[b], nxt[a]

    low = horizon // 2
    choices = horizon - low + 1
    queries = []
    while len(queries) < m:
        # Review vessels on the same port's board together. Their next
        # individual reviews can be different numbers of days away.
        base, days, slots = boards[choose(len(boards))]
        today = base + choose(days) * slots
        lead = choose(slots)
        for shift in range(min(slots, m - len(queries))):
            start = today + (lead + shift) % slots
            steps = low + choose(choices)
            queries.append((start, steps if queries else horizon))

    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Count the current duty before moving to the next day's assignment."""
    results = []
    append = results.append
    for slot, days in queries:
        balance = 0
        for _ in range(days):
            balance += cost[slot]
            slot = nxt[slot]
        append((slot, balance))
    return tuple(results)
