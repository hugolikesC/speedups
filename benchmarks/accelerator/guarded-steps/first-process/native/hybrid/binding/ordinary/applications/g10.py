"""How many tiles does a floor cleaner cover between automatic returns to its charging dock?"""


def solve(seed, n):
    full = 40 + seed % 60
    rate = 3 + seed // 60 % 7
    energy = full
    docked = 0
    cleaned = 0
    stops = 0
    for i in range(n):
        if docked == 1:
            energy += rate
            if energy >= full:
                energy = full
                docked = 0
        else:
            energy -= 1
            cleaned += 1
            if energy == 0:
                docked = 1
                stops += 1
    return cleaned, stops, energy


def control(seed, n):
    full = 40 + seed % 60
    rate = 3 + seed // 60 % 7
    cycle = full + (full + rate - 1) // rate
    trips, tail = divmod(n, cycle)
    cleaned = trips * full + min(tail, full)
    if tail < full:
        return cleaned, trips, full - tail
    return cleaned, trips + 1, rate * (tail - full)
