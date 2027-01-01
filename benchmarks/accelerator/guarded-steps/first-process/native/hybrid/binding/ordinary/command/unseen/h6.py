"""How many stock bars and how much scrap does a two-rack best-fit cutting station consume?"""


def solve(seed, n):
    stream = seed
    size = 5500 + seed % 1001
    left = size
    right = size
    bars = 2
    waste = 0
    for order in range(n):
        stream = stream * 69621 % 2147483647
        cut = 450 + stream % 1691
        if left >= cut and (right < cut or left <= right):
            left -= cut
        elif right >= cut:
            right -= cut
        else:
            bars += 1
            if left <= right:
                waste += left
                left = size - cut
            else:
                waste += right
                right = size - cut
    return bars, waste, left + right


def control(seed, n):
    stream = seed
    size = 5500 + seed % 1001
    short = long = size
    used = 0
    bars = 2
    for _ in range(n):
        stream = stream * 69621 % 2147483647
        cut = 450 + stream % 1691
        used += cut
        if short >= cut:
            short -= cut
            continue
        if long >= cut:
            long -= cut
        else:
            bars += 1
            short = size - cut
        if short > long:
            short, long = long, short
    spare = short + long
    return bars, bars * size - used - spare, spare
