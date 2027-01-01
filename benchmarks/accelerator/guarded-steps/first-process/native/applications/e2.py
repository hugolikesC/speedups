"""How soon can a part finish on either assembly line when successive operations alternate and changing lines costs time?"""


def initial(seed):
    a = seed % 13
    b = seed // 11 % 17
    first_a = 2 + seed % 9
    first_b = 8 + seed // 3 % 12
    second_a = 8 + seed // 5 % 11
    second_b = 2 + seed // 7 % 8
    ab = 1 + seed // 13 % 7
    ba = 1 + seed // 23 % 6
    return a, b, first_a, first_b, second_a, second_b, ab, ba


def step(a, b, cost_a, cost_b, next_a, next_b, ab, ba):
    start_a = a if a <= b + ba else b + ba
    start_b = b if b <= a + ab else a + ab
    a = start_a + cost_a
    b = start_b + cost_b
    return a, b, next_a, next_b, cost_a, cost_b, ab, ba


def _combine(later, earlier):
    # For each pair of endpoints, choose the cheaper intermediate line.
    a, b, c, d = later
    p, q, r, s = earlier
    return min(a + p, b + r), min(a + q, b + s), min(c + p, d + r), min(c + q, d + s)


def control(state, ticks):
    a, b, p, q, r, s, ab, ba = state
    pairs, odd = divmod(ticks, 2)
    if pairs:
        block = _combine((r, r + ba, s + ab, s), (p, p + ba, q + ab, q))
        while pairs:
            if pairs % 2:
                x, y, z, w = block
                a, b = min(a + x, b + y), min(a + z, b + w)
            pairs //= 2
            if pairs:
                block = _combine(block, block)
    if odd:
        a, b = p + min(a, b + ba), q + min(a + ab, b)
        p, q, r, s = r, s, p, q
    return a, b, p, q, r, s, ab, ba
