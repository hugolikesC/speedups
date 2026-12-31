"""Synthetic print costs across independently scheduled dispatch options."""

from itertools import product


SOURCE = "sum(((job[1] * quote[1] - job[2] * quote[2]) * job[3] + quote[3]) * plan[0] for job in jobs for slot in slots for quote in quotes if quote[0] == job[0] for courier in couriers if slot[0] < courier[0] for plan in plans for depot in depots)"


def _column(values):
    return tuple((value, 0, 0, 0) for value in values)


def _case(label, jobs, quotes, *, slots=(540,), pickups=(541,), runs=(1,), depots=1):
    data = dict(jobs=jobs, slots=_column(slots), quotes=quotes,
                couriers=_column(pickups), plans=_column(runs),
                depots=_column(range(depots)))

    # Independent ledger. Price both versions in full before subtracting.
    revised = previous = adjustments = 0
    for job, slot, quote, courier, plan, depot in product(*data.values()):
        if job[0] != quote[0] or courier[0] <= slot[0]:
            continue
        copies = job[3] * plan[0]
        revised += copies * job[1] * quote[1]
        previous += copies * job[2] * quote[2]
        adjustments += plan[0] * quote[3]
    return label, SOURCE, data, revised - previous + adjustments


def cases():
    return (
        _case("one-unit credit",
              ((1, 1000000, 999999, 1000000),),
              ((1, 999998, 999999, 999999),), runs=(1000000,)),
        _case("signed minimum",
              ((2, 1, 257, 65536),), ((2, 65536, 65536, 0),),
              runs=(32768,), depots=256),
        _case("past signed maximum",
              ((2, 257, 1, 65536),), ((2, 65536, 65536, 0),),
              runs=(32768,), depots=256),
        _case("offsetting quotes",
              ((7, 800, 800, 500000),),
              ((7, 500001, 1, 0), (7, 1, 500001, 1)),
              slots=(600, 600, 720), pickups=(600, 601, 720, 721),
              runs=(1000000,), depots=2),
        _case("missed pickups",
              ((3, 256, 16, 750000),), ((3, 800000, 3750, 500),),
              slots=(990, 991), pickups=(980, 990), runs=(500000,)),
        _case("no depots",
              ((4, 64, 32, 700000),), ((4, 250000, 125000, -150),),
              runs=(300000,), depots=0),
        _case("mixed catalog",
              ((1, 40, 42, 300), (2, 8, 6, 900), (3, 24, 24, 600)),
              ((2, 100, 110, -350), (1, 50, 55, 500), (4, 90, 10, 0)),
              slots=(600, 720, 840), pickups=(600, 720, 900),
              runs=(4, 12), depots=48),
        _case("repeated savings",
              ((9, 2, 320, 500000), (9, 2, 320, 500000), (10, 14, 12, 500)),
              ((9, 20000, 750000, -40), (9, 15000, 101000, -10)),
              slots=(480, 600), pickups=(480, 600, 900, 900),
              runs=(500000, 500000), depots=3),
    )
