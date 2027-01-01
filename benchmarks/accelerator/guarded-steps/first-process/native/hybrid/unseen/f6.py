"""How much electricity does a rooftop battery import and export over repeated eight-hour solar windows?"""


def initial(seed):
    draw = 6 + seed // 61 % 24
    capacity = 16 * draw + 120 + seed % 601
    return seed % 24, seed % capacity, capacity, 15 + seed % 46, draw, 0, 0


def step(hour, stock, capacity, surplus, draw, bought, sold):
    if hour < 8:
        stock += surplus
        if stock > capacity:
            sold += stock - capacity
            stock = capacity
    else:
        stock -= draw
        if stock < 0:
            bought -= stock
            stock = 0
    hour = (hour + 1) % 24
    return hour, stock, capacity, surplus, draw, bought, sold


def control(state, ticks):
    hour, stock, capacity, surplus, draw, bought, sold = state
    while ticks:
        if hour == 0 and ticks >= 24 and stock <= capacity - 16 * draw:
            # After one night the dawn balance has a tighter upper bound.
            # Whole-day drift can then saturate only one end of that range.
            days, ticks = divmod(ticks, 24)
            stock += days * (8 * surplus - 16 * draw)
            ceiling = capacity - 16 * draw
            sold += max(0, stock - ceiling)
            bought += max(0, -stock)
            stock = min(ceiling, max(stock, 0))
        elif hour < 8:
            span = min(8 - hour, ticks)
            stock += span * surplus
            sold += max(0, stock - capacity)
            stock = min(stock, capacity)
            hour += span
            ticks -= span
        else:
            span = min(24 - hour, ticks)
            stock -= span * draw
            bought += max(0, -stock)
            stock = max(0, stock)
            hour = (hour + span) % 24
            ticks -= span
    return hour, stock, capacity, surplus, draw, bought, sold
