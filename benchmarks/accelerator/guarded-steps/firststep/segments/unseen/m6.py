"""Score continuous ten-pin bowling practice including only bonuses earned so far."""


def solve(seed, n):
    stream = seed
    first = 1
    pins = 10
    one = 0
    two = 0
    score = 0
    frames = 0
    strikes = 0
    spares = 0
    for i in range(n):
        stream = (stream * 1103515245 + 12345) % 2147483648
        down = (stream // 65536) % (pins + 1)
        score += down * (1 + one + two)
        one = two
        two = 0
        if first and down < 10:
            pins -= down
            first = 0
        else:
            frames += 1
            if first:
                strikes += 1
                two = 1
            elif down == pins:
                spares += 1
                one = 1
            first = 1
            pins = 10
    return frames, score, strikes, spares


def control(seed, n):
    state = seed
    frames = score = strikes = spares = 0
    bonus = prior_strike = 0
    while n:
        state = (1103515245 * state + 12345) & 2147483647
        a = (state >> 16) % 11
        score += a * (1 + bonus)
        n -= 1
        if a == 10:
            strikes += 1
            bonus = 1 + prior_strike
            prior_strike = 1
        else:
            if not n:
                break
            state = (1103515245 * state + 12345) & 2147483647
            b = (state >> 16) % (11 - a)
            score += b * (1 + prior_strike)
            n -= 1
            bonus = int(a + b == 10)
            spares += bonus
            prior_strike = 0
        frames += 1
    return frames, score, strikes, spares
