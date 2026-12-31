"""Weekly pallet reservations, departures and terminal charges."""


def _day(haul, rush, fee, first, second, third):
    received = first + second + third
    if haul:
        # Ship the nearest booking and any same-day additions before intake.
        return (
            (0, 1, 0, 0, 0, 0, first),
            (0, 0, 1, 0, 0, 0, second),
            (0, 0, 0, 0, 0, 0, third),
            (1, 0, 0, 1, 0, 0, rush),
            (0, 1, 1, 0, 1, 0, received),
            (haul, fee, fee, 0, 0, 1, haul*rush + fee*received),
        )
    return (
        (1, 0, 0, 0, 0, 0, first),
        (0, 1, 0, 0, 0, 0, second),
        (0, 0, 1, 0, 0, 0, third),
        (0, 0, 0, 1, 0, 0, 0),
        (1, 1, 1, 0, 1, 0, received),
        (fee, fee, fee, 0, 0, 1, fee*received),
    )


def generate(seed, ticks):
    # Integer scenario fields select demand, tariffs and opening balances.
    volume = 1 + (seed & 3)
    rate = 3200 + 50 * ((seed >> 2) & 31)
    storage = 18 + ((seed >> 7) & 7)
    first = 20 + 4*volume + ((seed >> 10) & 7)
    second = 9 + 2*volume + ((seed >> 13) & 7)
    third = 3 + volume + ((seed >> 16) & 7)
    shipped = 40 + 5*volume + ((seed >> 19) & 31)
    nights = 3*shipped + 2*first + second
    billed = rate*shipped + storage*nights
    state = (first, second, third, shipped, nights, billed)

    # Monday through Sunday. Intake continues between departures.
    v = volume
    schedule = (
        _day(rate,     2*v, storage,    6*v, 4*v, 2*v),
        _day(0,          0, storage,   10*v, 5*v, 3*v),
        _day(rate+150,   v, storage,    7*v, 4*v,   v),
        _day(0,          0, storage,    9*v, 6*v, 2*v),
        _day(rate+450, 3*v, storage,    5*v, 3*v, 2*v),
        _day(0,          0, storage+5,  3*v, 2*v,   v),
        _day(0,          0, storage+5,  2*v,   v,   v),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    first, second, third, shipped, nights, billed = state
    days = tuple(
        (step[0][6], step[1][6], step[2][6], step[3][6],
         step[5][0] if step[3][0] else 0, step[5][2])
        for step in schedule
    )
    day = 0
    for _ in range(ticks):
        near, middle, far, rush, haul, fee = days[day]
        if haul:
            load = first + rush
            shipped += load
            billed += haul * load
            first, second, third = second, third, 0
        first += near
        second += middle
        third += far
        waiting = first + second + third
        nights += waiting
        billed += fee * waiting
        day += 1
        if day == 7:
            day = 0
    return first, second, third, shipped, nights, billed
