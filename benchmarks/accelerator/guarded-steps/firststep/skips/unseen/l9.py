"""Find the best and next lower distinct bids including one standing offer."""


def solve(data, seed):
    best = seed % 256
    second = -1
    for x in data:
        if x > best:
            second = best
            best = x
        elif x < best and x > second:
            second = x
    return best, second


def control(data, seed):
    standing = seed % 256
    if (standing == 255 or 255 in data) and (standing == 254 or 254 in data):
        return 255, 254
    offers = set(data)
    offers.add(standing)
    best = max(offers)
    offers.remove(best)
    return best, max(offers, default=-1)
