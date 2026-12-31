"""Jump to the closing odometer and the last two billing readings."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    meter, workshop, tyres, paid, reserve = state
    a, b, c, d, e, f, g, h = schedule
    if ticks < 3:
        # Neither contract has invoiced yet.
        meter += a[0][5]
        reserve += a[4][5]
        if ticks == 2:
            meter += b[0][5]
            reserve += b[4][5]
        return meter, workshop, tyres, paid, reserve

    p1 = a[0][5]
    p2 = p1 + b[0][5]
    p3 = p2 + c[0][5]
    p4 = p3 + d[0][5]
    p5 = p4 + e[0][5]
    p6 = p5 + f[0][5]
    p7 = p6 + g[0][5]
    period = p7 + h[0][5]
    cycles, phase = divmod(ticks, 8)
    completed = cycles * period
    base = meter + completed
    distance = completed + (0, p1, p2, p3, p4, p5, p6, p7)[phase]

    # Each rate is constant across its provider's invoices. The encoded
    # payment offset already includes the kilometres on the billing date.
    tyre_rate = -c[3][2]
    workshop_rate = -e[3][1]
    tyre_fee = c[3][5] - tyre_rate * c[0][5]
    if phase < 3:
        last_tyres = base - h[0][5]
    else:
        last_tyres = base + (p7 if phase == 7 else p3)
    charge = tyre_rate * (last_tyres - tyres) + ((ticks + 1) // 4) * tyre_fee

    if ticks >= 5:
        workshop_fee = e[3][5] - workshop_rate * e[0][5]
        last_workshop = base + p5
        if phase < 5:
            last_workshop -= period
        charge += workshop_rate * (last_workshop - workshop) + ((ticks + 3) // 8) * workshop_fee
        workshop = last_workshop

    deposit = distance * (workshop_rate + tyre_rate + 2)
    return meter + distance, workshop, last_tyres, paid + charge, reserve + deposit - charge
