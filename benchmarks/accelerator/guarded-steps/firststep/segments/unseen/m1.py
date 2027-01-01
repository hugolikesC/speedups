"""Sum the hits and radial weight inside a target for a two-axis scanning mirror."""


def solve(seed, n):
    col = seed % 101
    row = seed // 101 % 103
    radius = 24 + seed % 20
    limit = radius * radius
    hits = 0
    weight = 0
    for i in range(n):
        dx = col - 50
        dy = row - 51
        distance = dx * dx + dy * dy
        if distance <= limit:
            hits += 1
            weight += limit - distance
        col = (col + 7) % 101
        row = (row + 11) % 103
    return hits, weight


def control(seed, n):
    from math import isqrt
    turns, tail = divmod(n, 101 * 103)
    radius = 24 + seed % 20
    limit = radius * radius
    hits = weight = 0
    if turns:
        # A full sweep visits each grid point once. Sum each chord exactly.
        for x in range(-radius, radius + 1):
            slack = limit - x * x
            height = isqrt(slack)
            width = 2 * height + 1
            hits += width
            weight += width * slack - height * (height + 1) * width // 3
        hits *= turns
        weight *= turns
    if tail:
        x0, y0 = seed % 101, seed // 101 % 103
        xs = [((x0 + 7 * j) % 101 - 50) ** 2 for j in range(min(101, tail))]
        ys = [((y0 + 11 * j) % 103 - 51) ** 2 for j in range(min(103, tail))]
        for j in range(tail):
            amount = limit - xs[j % 101] - ys[j % 103]
            if amount >= 0:
                hits += 1
                weight += amount
    return hits, weight
