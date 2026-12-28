"""Daily cutting orders with preallocated stock, machine time and supplier slots."""

from random import Random


def compute(row):
    """Return stock used, pieces cut, overtime quarters, bought, backordered."""
    ordered = row[2]
    ready = row[3]
    if ready >= ordered:
        return ordered, 0, 0, 0, 0

    needed = ordered - ready
    blanks = row[4]
    made = quarters = 0
    if blanks:
        made = min(needed, blanks)
        cycle = row[6]
        regular = 60 * (row[7] - row[5])
        extra = made * cycle - regular
        if extra > 0:
            budget = row[8] * 900
            if extra > budget:
                made = max(0, (regular + budget) // cycle)
                extra = made * cycle - regular
            if made and extra > 0:
                quarters = (extra + 899) // 900

    left = needed - made
    if not left:
        return ready, made, quarters, 0, 0
    bought = min(left, row[9])
    return ready, made, quarters, bought, left - bought


def special(rows, requests):
    """Fused order release loop using the entire available time as a limit."""
    plans = []
    append = plans.append
    for _, _, ordered, ready, blanks, setup, cycle, minutes, allowed, supply in rows:
        if ready >= ordered:
            append((ordered, 0, 0, 0, 0))
            continue
        left = ordered - ready
        made = left if left <= blanks else blanks
        overtime = 0
        if made:
            standard = (minutes - setup) * 60
            capacity = (standard + 900 * allowed) // cycle
            if capacity < made:
                made = capacity if capacity > 0 else 0
            if made:
                overrun = cycle * made - standard
                if overrun > 0:
                    overtime = (overrun + 899) // 900
                left -= made
        bought = supply if supply < left else left
        append((ready, made, overtime, bought, left - bought))
    return tuple(plans)


def cases(seed):
    """Paired 30-day schedules. Only late order quantities differ."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    regular = []
    for day in range(1, 31):
        for profile in range(8):
            lot = 24 + 12 * profile
            half = lot // 2
            ordered = half * (1, 2, 2, 2, 3, 4)[pick(6)]
            ready = half * (0, 0, 1, 1, 2, 3)[pick(6)]
            blanks = half * (0, 2, 3, 4, 4, 6)[pick(6)]
            setup = 0 if pick(3) == 0 else 4 + 3 * (profile % 4)
            cycle = (2700 + half) // lot
            minutes = 15 * (2 + pick(5))
            allowed = pick(5)
            supply = half * pick(3)
            regular.append((day, profile, ordered, ready, blanks, setup, cycle,
                            minutes, allowed, supply))

    spikes = []
    for row in regular:
        day, profile, ordered = row[:3]
        if 21 <= day <= 23 or day >= 27:
            lot = 24 + 12 * profile
            ordered += lot * (2 + pick(3)) + pick(lot // 2)
            row = (day, profile, ordered) + row[3:]
        spikes.append(row)
    return {"ordinary": (tuple(regular), ()), "adverse": (tuple(spikes), ())}
