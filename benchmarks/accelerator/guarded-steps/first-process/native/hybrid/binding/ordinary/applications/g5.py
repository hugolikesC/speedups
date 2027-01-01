"""How many whole bags of compost are ready for weekly collection as kitchen scraps break down?"""


def solve(seed, n):
    raw = seed % 3000
    cured = seed % 500
    daily = 80 + seed % 80
    bags = 0
    for i in range(n):
        if i % 7 < 5:
            raw += daily
        else:
            raw += 2 * daily
        change = raw // 13
        raw -= change
        cured += change
        if i % 7 == 6:
            bags += cured // 1000
            cured %= 1000
    return raw, cured, bags


def control(seed, n):
    initial = seed % 3000
    raw = initial
    daily = 80 + seed % 80
    inputs = [daily] * 5 + [2 * daily] * 2
    weeks, rest = divmod(n, 7)
    for _ in range(weeks):
        old = raw
        for amount in inputs:
            raw += amount
            raw -= raw // 13
        if raw == old:
            break
    # At a weekly boundary all cured material except the remainder is bagged.
    bags, cured = divmod(seed % 500 + initial + weeks * 9 * daily - raw, 1000)
    for amount in inputs[:rest]:
        raw += amount
        portion = raw // 13
        cured += portion
        raw -= portion
    return raw, cured, bags
