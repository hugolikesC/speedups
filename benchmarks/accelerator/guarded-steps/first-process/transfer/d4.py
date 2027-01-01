"""How much fresh produce sells, expires or runs short under daily first-in first-out restocking?"""


def initial(seed):
    return seed + 1, seed % 7, seed // 7 % 11, 12, 29 + seed % 20, seed % 7, 0, 0, 0


def step(trace, old, middle, fresh, target, day, sold, lost, spoiled):
    trace = (69621 * trace + 37) % 2147483629
    demand = 5 + trace % 19
    if day >= 5:
        demand += 12
    sold += demand
    if demand >= old:
        demand -= old
    else:
        spoiled += old - demand
        demand = 0
    if demand >= middle:
        demand -= middle
        middle = 0
    else:
        middle -= demand
        demand = 0
    if demand > fresh:
        short = demand - fresh
        sold -= short
        lost += short
        fresh = 0
    else:
        fresh -= demand
    day = (day + 1) % 7
    need = target - middle - fresh
    if day >= 5:
        need += 12
    order = (need + 5) // 6 * 6 if need > 0 else 0
    return trace, middle, fresh, order, target, day, sold, lost, spoiled


def control(state, ticks):
    trace, old, middle, fresh, target, day, sold, lost, spoiled = state
    for _ in range(ticks):
        trace = (69621 * trace + 37) % 2147483629
        demand = (17 if day >= 5 else 5) + trace % 19
        stock = old + middle + fresh
        used = stock if stock < demand else demand
        sold += used
        lost += demand - used
        # The unsold suffix consists of the freshest units first.
        remaining = stock - used
        newest = fresh if remaining >= fresh else remaining
        older = remaining - newest
        if older > middle:
            older = middle
        spoiled += remaining - newest - older
        day = (day + 1) % 7
        goal = target + 12 if day >= 5 else target
        shortfall = goal - older - newest
        order = (shortfall + 5) // 6 * 6 if shortfall > 0 else 0
        old, middle, fresh = older, newest, order
    return trace, old, middle, fresh, target, day, sold, lost, spoiled
