"""What does a rider spend with zone fares, free transfers for ninety minutes and a daily cap?"""


def solve(seed, n):
    stream = seed
    minute = seed % 1440
    cap = 900 + seed // 1440 % 501
    paid_today = 0
    expiry = 0
    spent = 0
    transfers = 0
    saved = 0
    for ride in range(n):
        stream = stream * 16807 % 2147483647
        minute += 12 + stream % 230
        if minute >= 1440:
            minute -= 1440
            paid_today = 0
            expiry = 0
        if minute < expiry:
            transfers += 1
        else:
            expiry = minute + 90
            fare = 225 + 65 * (stream // 230 % 4)
            if paid_today + fare > cap:
                saved += paid_today + fare - cap
                fare = cap - paid_today
            paid_today += fare
            spent += fare
    return spent, transfers, saved


def control(seed, n):
    stream = seed
    clock = seed % 1440
    cap = 900 + seed // 1440 % 501
    midnight = 1440
    expires = full = spent = free = uncapped = 0
    for _ in range(n):
        stream = stream * 16807 % 2147483647
        clock += stream % 230 + 12
        if clock >= midnight:
            spent += min(full, cap)
            full = expires = 0
            midnight += 1440
        if clock < expires:
            free += 1
        else:
            expires = clock + 90
            amount = 225 + 65 * (stream // 230 % 4)
            full += amount
            uncapped += amount
    spent += min(full, cap)
    return spent, free, uncapped - spent
