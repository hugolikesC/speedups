"""How many sales does a pharmacy lose while waiting for its next stock delivery?"""


def initial(seed):
    return (seed + 1, 60 + seed % 61, 0, 0, 0, 0, 0, 0)


def step(pulse, stock, inbound, due, sold, lost, orders, stock_days):
    if due > 0:
        due -= 1
        if due == 0:
            stock += inbound
            inbound = 0

    pulse = pulse * 48271 % 2147483647
    demand = 9 + pulse % 18
    if pulse % 37 == 0:
        demand += 14
    filled = demand if demand <= stock else stock
    stock -= filled
    sold += filled
    lost += demand - filled
    stock_days += stock

    if stock <= 44 and inbound == 0:
        inbound = 120 - stock
        due = 2 + pulse // 43 % 3
        orders += 1
    return (pulse, stock, inbound, due, sold, lost, orders, stock_days)


def control(state, ticks):
    pulse, stock, inbound, due, sold, lost, orders, stock_days = state
    for _ in range(ticks):
        if due == 1:
            stock += inbound
            due = inbound = 0
        elif due:
            due -= 1
        pulse = pulse * 48271 % 2147483647
        demand = 9 + pulse % 18
        if pulse % 37 == 0:
            demand += 14
        if demand > stock:
            lost += demand - stock
            sold += stock
            stock = 0
        else:
            sold += demand
            stock -= demand
        stock_days += stock
        if due == 0 and stock <= 44:
            inbound = 120 - stock
            orders += 1
            due = pulse // 43 % 3 + 2
    return (pulse, stock, inbound, due, sold, lost, orders, stock_days)
