"""Delivery tote transfers across local zones with scheduled relay loops."""

from math import isqrt


def generate(seed, n, m, horizon):
    """Use adjacent zone handoffs and a fixed three-minute allowance per leg."""
    state = seed & 4294967295

    def pick(count):
        nonlocal state
        state = (1664525 * state + 1013904223) & 4294967295
        return state * count // 4294967296

    width = min(isqrt(n), 8 + pick(15))
    nxt = [0] * n
    base = 0
    if width == 1:
        # A depot alone or a two-stop shuttle with an optional feeder.
        if n >= 2:
            nxt[0] = 1
        if n == 3:
            nxt[2] = 1
        base = n

    while n - base >= 2 * width:
        height = min(5 + pick(17), (n - base) // width)
        west = pick(width // 3) + 1 if width >= 4 else 0
        east = width - 1 - (pick(width // 3) + 1 if width >= 4 else 0)
        north = pick(height // 3) + 1 if height >= 4 else 0
        south = height - 1 - (pick(height // 3) + 1 if height >= 4 else 0)
        for y in range(height):
            for x in range(width):
                zone = base + y * width + x
                # Outside the loop, align with its columns and then its rows.
                if x < west:
                    move = 1
                elif x > east:
                    move = -1
                elif y < north:
                    move = width
                elif y > south:
                    move = -width
                # The regular van goes clockwise around the four sides.
                elif y == north and x < east:
                    move = 1
                elif x == east and y < south:
                    move = width
                elif y == south and x > west:
                    move = -1
                elif x == west and y > north:
                    move = -width
                else:
                    # Interior collection lanes reach the closer side street.
                    move = -1 if x - west <= east - x else 1
                nxt[zone] = zone + move
        base += width * height

    # A partial district feeds north into the last complete district.
    for zone in range(base, n):
        nxt[zone] = zone - width

    cost = []
    busy = []
    for zone in range(n):
        totes = 1 + pick(8)
        travel = 70 + pick(121)
        handling = 10 + 9 * totes
        cost.append(travel + handling - 180)
        if totes >= 6:
            busy.append(zone)

    # Dispatch reviews sample high-volume pickup zones more frequently.
    queries = []
    low = horizon // 2
    for i in range(m):
        start = busy[pick(len(busy))] if busy and pick(2) else pick(n)
        steps = horizon if i == 0 else low + pick(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for zone, steps in queries:
        deviation = 0
        for _ in range(steps):
            deviation += cost[zone]
            zone = nxt[zone]
        answers.append((zone, deviation))
    return tuple(answers)
