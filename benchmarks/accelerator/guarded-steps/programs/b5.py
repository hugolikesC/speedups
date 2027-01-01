"""What margin does a shop earn when it adjusts prices to recent sales and runs a weekly promotion?"""


def initial(seed):
    return (seed, seed // 29 % 7, 900 + 25 * (seed % 29), 25, 0, 0)


def step(pulse, weekday, price, trend, sold, margin):
    pulse = (1103515245 * pulse + 12345) % 2147483648
    offer = price - 100 if weekday == 6 else price
    units = (1850 - offer) // 25 + pulse // 128 % 17 - 8
    if units > 44:
        units = 44
    sold += units
    margin += units * (offer - 715)

    trend = (3 * trend + units + 2) // 4
    if trend > 28 and price < 1600:
        price += 25
    elif trend < 22 and price > 900:
        price -= 25
    weekday = (weekday + 1) % 7
    return (pulse, weekday, price, trend, sold, margin)


def control(state, ticks):
    pulse, weekday, price, trend, sold, margin = state
    # All prices are whole multiples of 25 cents.
    bands = price // 25
    for _ in range(ticks):
        pulse = (1103515245 * pulse + 12345) % 2147483648
        charged = bands
        weekday += 1
        if weekday == 7:
            weekday = 0
            charged -= 4
        units = 66 - charged + pulse // 128 % 17
        if units > 44:
            units = 44
        margin += (25 * charged - 715) * units
        sold += units
        trend += (units - trend + 2) // 4
        if trend > 28:
            if bands < 64:
                bands += 1
        elif trend < 22 and bands > 36:
            bands -= 1
    return (pulse, weekday, 25 * bands, trend, sold, margin)
