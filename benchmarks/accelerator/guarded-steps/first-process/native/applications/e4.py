"""How much liquid moves between identical tanks when a reversible pump balances them in whole units?"""


def initial(seed):
    left = 100000000 + 5 * seed
    right = 100000031 + 37 * seed % 500000000
    limit = 27 + seed % 887
    return left, right, limit, 0, 0


def step(left, right, limit, pumped, active):
    if left > right + 1:
        amount = (left - right) // 2
        if amount > limit:
            amount = limit
        left -= amount
        right += amount
        pumped += amount
        active += 1
    elif right > left + 1:
        amount = (right - left) // 2
        if amount > limit:
            amount = limit
        right -= amount
        left += amount
        pumped += amount
        active += 1
    return left, right, limit, pumped, active


def control(state, ticks):
    left, right, limit, pumped, active = state
    volume = min(abs(left - right) // 2, ticks * limit)
    transfer = volume if left > right else -volume
    runs = (volume + limit - 1) // limit
    return left - transfer, right + transfer, limit, pumped + volume, active + runs
