"""Preview walking distances along synthetic gallery guide routes."""


def _numbers(seed):
    state = seed % 2147483646 + 1
    while True:
        state = state * 48271 % 2147483647
        yield state - 1


def generate(seed, n, m, horizon):
    draws = _numbers(seed)
    nxt = [0] * n
    cost = [0] * n
    entrances = []
    first = 0
    while first < n:
        size = min(n - first, 22 + next(draws) % 75)
        if n - first - size < 10:
            size = n - first
        retrace = next(draws) % 3 != 0
        if retrace and size % 2 and first + size < n:
            size -= 1
        stop = first + size
        if retrace and size % 2 == 0:
            # One outward card and one return card for each physical leg.
            entrances.append(first)
            for outward in range(first, stop, 2):
                inward = outward + 1
                nxt[outward] = outward + 2 if inward + 1 < stop else inward
                nxt[inward] = inward - 2 if outward > first else first
                distance = 14 + next(draws) % 53
                cost[outward] = cost[inward] = distance
        else:
            # Separate rooms feed a shared corridor and a stationary exit.
            exit_card = stop - 1
            nxt[exit_card] = exit_card
            corridor = exit_card - min(size // 4, 2 + next(draws) % 5)
            for card in range(corridor, exit_card):
                nxt[card] = card + 1
                cost[card] = 54 + next(draws) % 112
            room = first
            while room < corridor:
                entrances.append(room)
                end = min(corridor, room + 5 + next(draws) % 12)
                if corridor - end < 4:
                    end = corridor
                for card in range(room, end - 1):
                    nxt[card] = card + 1
                    cost[card] = 14 + next(draws) % 53
                nxt[end - 1] = corridor
                cost[end - 1] = 35 + next(draws) % 67
                room = end
            if size == 1:
                entrances.append(exit_card)
        first = stop

    # A planner often compares several distances from one departure point.
    queries = []
    left = 0
    low = horizon // 2
    span = horizon - low + 1
    for i in range(m):
        if not left:
            left = 1 + next(draws) % 5
            if next(draws) % 5 < 3:
                start = entrances[next(draws) % len(entrances)]
            else:
                start = next(draws) % n
        left -= 1
        draw = next(draws) * 2147483646 + next(draws)
        steps = horizon if i == 0 else low + draw % span
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    result = []
    append = result.append
    for card, steps in queries:
        distance = 0
        for _ in range(steps):
            distance += cost[card]
            card = nxt[card]
        append((card, distance))
    return tuple(result)
