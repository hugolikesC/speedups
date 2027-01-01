"""Can a rainwater tank cover greenhouse demand through dry spells?"""


def solve(seed, n):
    stream = seed
    capacity = 480 + seed % 601
    level = capacity // 2
    daily = 32 + seed // 601 % 17
    spilled = 0
    deficit = 0
    dry = 0
    longest = 0
    for day in range(n):
        stream = stream * 48271 % 2147483647
        rain = stream % 151 if stream // 151 % 5 < 3 else 0
        level += rain
        if level > capacity:
            spilled += level - capacity
            level = capacity
        need = daily + (8 if rain == 0 else 0)
        if level < need:
            deficit += need - level
            level = 0
            dry += 1
            if dry > longest:
                longest = dry
        else:
            level -= need
            dry = 0
    return level, spilled, deficit, longest


def control(seed, n):
    stream = seed
    cap = 480 + seed % 601
    level = cap // 2
    daily = 32 + seed // 601 % 17
    overflow = shortage = run = worst = 0
    for _ in range(n):
        stream = stream * 48271 % 2147483647
        rain = stream % 151 if stream // 151 % 5 < 3 else 0
        if rain:
            level += rain
            if level > cap:
                overflow += level - cap
                level = cap
        else:
            level -= 8
        level -= daily
        if level < 0:
            shortage -= level
            level = 0
            run += 1
        elif run:
            if run > worst:
                worst = run
            run = 0
    return level, overflow, shortage, max(worst, run)
