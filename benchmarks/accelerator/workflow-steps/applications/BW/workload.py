"""Forecast the signed minute balance of rotating maintenance appointments."""


def generate(seed, n, m, horizon):
    # Fixed integer draws keep the synthetic routes reproducible.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    # Work order numbers are independent of the order in which crews visit.
    order = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        order[i], order[j] = order[j], order[i]

    nxt = [0] * n
    cost = [0] * n
    handoffs = []
    # Each pair gives a booked slot and a typical on-site duration in minutes.
    routine = ((30, 23), (45, 36), (60, 49), (90, 78))
    first = 0
    while first < n:
        # Each crew owns one circuit and possibly some outstanding work.
        team_size = (6 + draw(5)) * (1, 5, 10, 20)[draw(4)]
        end = min(n, first + team_size)
        if n - end < 4:
            end = n
        backlog = (end - first) * draw(5) // 16
        regular_end = end - backlog
        buildings = []
        pos = first
        while pos < regular_end:
            buildings.append(order[pos])
            building_end = min(regular_end, pos + 2 + draw(6))
            changes_site = pos != first or building_end < regular_end
            for i in range(pos, building_end):
                visit = order[i]
                nxt[visit] = order[i + 1] if i + 1 < regular_end else order[first]
                slot, typical = routine[draw(len(routine))]
                service = typical + draw(17) - 8
                if changes_site and i + 1 == building_end:
                    transfer = 8 + draw(12)
                else:
                    transfer = 2 + draw(4)
                cost[visit] = service + transfer - slot
            pos = building_end
        handoffs.extend(buildings)

        # A catch-up list leads into the regular visit at that building.
        # The standing circuit never schedules those one-off tasks again.
        while pos < end:
            handoffs.append(order[pos])
            destination = buildings[draw(len(buildings))]
            batch_end = min(end, pos + 1 + draw(7))
            for i in range(pos, batch_end):
                visit = order[i]
                nxt[visit] = order[i + 1] if i + 1 < batch_end else destination
                service = 47 + draw(26)
                cost[visit] = service + (2 + draw(4)) - 60
            pos = batch_end
        first = end

    # Draw exactly one duration per request regardless of the horizon.
    # This keeps later choices of starting appointment unchanged.
    low = horizon // 2
    queries = []
    for i in range(m):
        if draw(4):
            start = handoffs[draw(len(handoffs))]
        else:
            start = draw(n)
        length = low + draw(horizon - low + 1)
        queries.append((start, horizon if i == 0 else length))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for visit, steps in queries:
        balance = 0
        for _ in range(steps):
            balance += cost[visit]
            visit = nxt[visit]
        append((visit, balance))
    return tuple(answers)
