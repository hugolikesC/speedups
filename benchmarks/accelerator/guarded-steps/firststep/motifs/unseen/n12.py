"""Count sharp crests in a rail profile and sum their heights above the higher neighbor."""


def solve(data, seed):
    margin = 2 + seed % 64
    older = 0
    center = 0
    seen = 0
    peaks = 0
    total = 0
    for x in data:
        if seen >= 2 and center - older >= margin and center - x >= margin:
            peaks += 1
            total += center - (x if x > older else older)
        older = center
        center = x
        seen += 1
    return peaks, total


def control(data, seed):
    limit = 2 + (seed & 63)
    samples = iter(data)
    last = next(samples, 0)
    rise = hits = prominence = 0
    for current in samples:
        drop = last - current
        if drop >= limit and rise >= limit:
            hits += 1
            prominence += min(drop, rise)
        last = current
        rise = -drop
    return hits, prominence
