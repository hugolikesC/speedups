"""Export complete pickup status pages for an equipment rental fleet."""

from random import Random


def compute(row):
    depot = row[0]
    product = row[1]
    queued = row[5]
    ready = row[2] - row[3] - row[4] - queued
    spare = ready - row[8]
    if spare >= 0:
        return depot, product, ready, spare, 0, 0

    gap = -spare
    slots = row[7]
    if slots == 0:
        return depot, product, ready, 0, 0, gap
    conditional = min(gap, slots, queued + row[6])
    return depot, product, ready, 0, conditional, gap - conditional


def special(rows, requests):
    """Export in a single pass over the inventory snapshot."""
    page = []
    append = page.append
    for depot, sku, total, out, repair, queue, due, slots, booked in rows:
        ready = total - out - repair - queue
        needed = booked - ready
        if needed <= 0:
            append((depot, sku, ready, -needed, 0, 0))
        else:
            supply = queue + due
            if supply > slots:
                supply = slots
            if supply > needed:
                supply = needed
            append((depot, sku, ready, 0, supply, needed - supply))
    return tuple(page)


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    catalog = tuple(1 + pick(32) for _ in range(36))
    ordinary = []
    adverse = []
    for depot in range(1, 11):
        scale = 75 + pick(51)
        for sku, stock in enumerate(catalog, 1001):
            total = stock * scale // 100
            repair = pick(1 + total // 8)
            usable = total - repair

            # Weekday bookings and a small backlog at the preparation bench.
            out = usable * (20 + pick(56)) // 100
            queue = pick(1 + min(3, usable - out))
            due = pick(1 + out // 2)
            slots = pick(2 + total // 5)
            booked = pick(1 + total // 2)
            ordinary.append((depot, sku, total, out, repair, queue, due, slots, booked))

            # A weekend changeover at the same depots, with many units still out.
            out = usable * (55 + pick(41)) // 100
            queue = pick(1 + usable - out)
            due = out * (25 + pick(51)) // 100
            slots = pick(1 + total // 5)
            booked = total * (25 + pick(41)) // 100
            adverse.append((depot, sku, total, out, repair, queue, due, slots, booked))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
