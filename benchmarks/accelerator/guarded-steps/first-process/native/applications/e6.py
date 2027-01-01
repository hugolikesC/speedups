"""Where do the stones end up in a six-cup sowing game that continues from the last occupied cup?"""


def initial(seed):
    hand = seed % 6
    a = 1 + seed // 6 % 3
    b = 1 + seed // 18 % 3
    c = 1 + seed // 54 % 3
    d = 1 + seed // 162 % 3
    e = 1 + seed // 486 % 3
    f = 1 + seed // 1458 % 3
    return hand, a, b, c, d, e, f


def step(hand, a, b, c, d, e, f):
    if hand == 0:
        stones = a
        a = 0
    elif hand == 1:
        stones = b
        b = 0
    elif hand == 2:
        stones = c
        c = 0
    elif hand == 3:
        stones = d
        d = 0
    elif hand == 4:
        stones = e
        e = 0
    else:
        stones = f
        f = 0
    rounds = stones // 6
    extra = stones % 6
    a += rounds + 1 if (5 - hand) % 6 < extra else rounds
    b += rounds + 1 if (6 - hand) % 6 < extra else rounds
    c += rounds + 1 if (7 - hand) % 6 < extra else rounds
    d += rounds + 1 if (8 - hand) % 6 < extra else rounds
    e += rounds + 1 if (9 - hand) % 6 < extra else rounds
    f += rounds + 1 if (10 - hand) % 6 < extra else rounds
    hand = (hand + extra) % 6
    return hand, a, b, c, d, e, f


def control(state, ticks):
    hand, *cups = state
    seen = {}
    while ticks:
        key = (hand, *cups)
        if key in seen:
            ticks %= seen[key] - ticks
            if not ticks:
                break
            seen.clear()
        seen[key] = ticks
        stones = cups[hand]
        cups[hand] = 0
        for _ in range(stones):
            hand = (hand + 1) % 6
            cups[hand] += 1
        ticks -= 1
    return hand, *cups
