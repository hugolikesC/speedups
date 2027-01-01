"""Calculate paying visits and parking revenue with a grace period and an eight-block cap."""


def solve(data, seed):
    grace = 5 + seed % 21
    rate = 1 + seed // 21 % 45
    paying = 0
    revenue = 0
    for x in data:
        if x > grace:
            blocks = (x - grace + 14) // 15
            if blocks > 8:
                blocks = 8
            revenue += blocks * rate
            paying += 1
    return paying, revenue


def control(data, seed):
    free = 5 + seed % 21
    price = 1 + seed // 21 % 45
    table = bytes(max(0, min(8, (minutes + 14 - free) // 15)) for minutes in range(256))
    billed = data.translate(table)
    return len(data) - billed.count(0), price * sum(billed)
