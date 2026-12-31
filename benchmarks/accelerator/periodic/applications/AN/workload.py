"""Weekly van mileage, two service contracts and a maintenance reserve."""

from itertools import cycle, islice


def generate(seed, ticks):
    # Integer sampling keeps the same route and prices across runtimes.
    source = seed & 0xFFFFFFFF

    def pick(count):
        nonlocal source
        source = (1664525 * source + 1013904223) & 0xFFFFFFFF
        return (source * count) >> 32

    odometer = 40000 + pick(150001)
    workshop = odometer - (2150 + pick(2001))
    tyres = odometer - (450 + pick(1401))
    paid = 100000 + pick(500001)
    reserve = 30000 + pick(60001)
    state = (odometer, workshop, tyres, paid, reserve)

    workshop_rate = 3 + pick(5)
    tyre_rate = 1 + pick(3)
    workshop_fee = 4500 + pick(4001)
    tyre_fee = 1000 + pick(2001)
    deposit_rate = workshop_rate + tyre_rate + 2
    schedule = []
    # The dispatch plan repeats every eight weeks. A servicing week has
    # a shorter route. The two invoices use different odometer readings.
    for week, base in enumerate((950, 1170, 820, 1290, 690, 1110, 860, 1260), 1):
        km = base + pick(181)
        w = workshop_rate if week == 5 else 0
        t = tyre_rate if week in (3, 7) else 0
        fee = workshop_fee if w else tyre_fee if t else 0
        rate = w + t
        fixed = fee + rate * km
        next_meter = (1, 0, 0, 0, 0, km)
        schedule.append((
            next_meter,
            next_meter if w else (0, 1, 0, 0, 0, 0),
            next_meter if t else (0, 0, 1, 0, 0, 0),
            (rate, -w, -t, 1, 0, fixed),
            (-rate, w, t, 0, 1, deposit_rate * km - fixed),
        ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    plan = []
    for step in schedule:
        km = step[0][-1]
        bill = step[3]
        fee = bill[-1] - bill[0] * km
        deposit = step[4][-1] + bill[-1]
        plan.append((km, -bill[1], -bill[2], fee, deposit))

    meter, workshop, tyres, paid, reserve = state
    for km, w, t, fee, deposit in islice(cycle(plan), ticks):
        meter += km
        reserve += deposit
        if w:
            charge = fee + w * (meter - workshop)
            workshop = meter
        elif t:
            charge = fee + t * (meter - tyres)
            tyres = meter
        else:
            continue
        paid += charge
        reserve -= charge
    return meter, workshop, tyres, paid, reserve
