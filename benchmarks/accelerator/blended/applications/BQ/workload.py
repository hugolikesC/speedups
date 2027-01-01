"""Quote cutting and drum hire in cents for a rope shop's daily lots.

Each successive lot needs a few more equal rope sections. Lots stay separate
for collection, so even a partly filled drum incurs a full day's rent. The
shop pays a premium for drums beyond its contracted stock. Some depots also
charge once per large lot for a forklift.

Collection normally happens on the cutting day. During a scheduled closure
each lot stays on its drums through the reopening day, which is billable too.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((8, 10, 12, 15, 18))
    initial = rng.randint(4, capacity)
    growth = rng.randint(1, 4)
    cut = rng.randint(15, 80)
    daily = rng.randint(90, 260)
    reserve = rng.randint(3, 6)
    premium = rng.randint(40, 150)
    start = rng.randint(7, 44)
    end = start + rng.randint(1, 5)

    sections = ("+", initial, ("*", growth, "x"))
    cutting = ("*", cut, sections)
    lift = 0
    if rng.randrange(2):
        minimum = rng.randint(8, 13)
        lift = ("if", "y", ">=", 0, 1, -minimum, rng.randint(750, 3500), 0)

    # (x-start)*(x-end) includes both closed dates at equality.
    days = ("if", "x", "<=", 1, -start - end, start * end,
            ("-", end + 2, "x"), 1)
    extra = ("if", "y", ">", 0, 1, -reserve,
             ("*", premium, ("-", "y", reserve)), 0)
    rental = ("*", days, ("+", ("*", daily, "y"), extra))
    invoice = ("+", ("+", cutting, lift), rental)
    return n, growth, initial + capacity - 1, capacity, invoice


def direct(n, a, b, d, expr):
    _, services, rental = expr
    _, cutting, lift = services
    cut = cutting[1]
    _, days, charges = rental
    end = days[6][1] - 2
    start = -days[4] - end
    _, standard, extra = charges
    daily = standard[1]
    reserve, premium = -extra[5], extra[6][1]
    total = 0
    sections = b - d + 1
    for day in range(n):
        full, remainder = divmod(sections, d)
        drums = full + (remainder != 0)
        collection = end + 1 if start <= day <= end else day
        rate = daily * drums + premium * max(0, drums - reserve)
        total += cut * sections + rate * (collection - day + 1)
        if lift and drums >= -lift[5]:
            total += lift[6]
        sections += a
    return total
