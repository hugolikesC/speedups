"""How many records come from each instrument when two periodic timestamp streams merge with the first winning ties?"""


def initial(seed):
    period_a = 17 + seed % 143
    period_b = 11 + seed // 31 % 173
    time_a = seed // 7 % period_a
    time_b = seed // 19 % period_b
    return time_a, time_b, period_a, period_b, 0, 0


def step(time_a, time_b, period_a, period_b, count_a, count_b):
    if time_a <= time_b:
        time_a += period_a
        count_a += 1
    else:
        time_b += period_b
        count_b += 1
    return time_a, time_b, period_a, period_b, count_a, count_b


def control(state, ticks):
    a, b, p, q, used_a, used_b = state
    # Take the largest i such that the last A precedes or ties the next B.
    i = min(ticks, max(0, (b - a + q * ticks + p) // (p + q)))
    j = ticks - i
    return a + i * p, b + j * q, p, q, used_a + i, used_b + j
