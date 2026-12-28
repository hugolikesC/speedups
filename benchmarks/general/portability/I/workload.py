"""Independent rental availability quotes for several small departments."""
from random import Random


def compute(row):
    """Return kits offered, kits short, then pieces from each of three sources."""
    size = row[2]
    wanted = row[3]
    needed = size * wanted
    free = row[4] - row[5]
    if free >= needed:
        return wanted, 0, needed, 0, 0

    deadline = row[6]
    cleaned = row[7] if row[8] <= deadline else 0
    if free + cleaned >= needed:
        return wanted, 0, free, needed - free, 0

    shipped = row[9] if row[10] <= deadline else 0
    available = free + cleaned + shipped
    if available >= needed:
        return wanted, 0, free, cleaned, needed - free - cleaned

    if row[11] == 0:
        return 0, wanted, 0, 0, 0
    kits = available // size
    used = kits * size
    shelf = free if free < used else used
    rest = used - shelf
    wash = cleaned if cleaned < rest else rest
    return kits, wanted - kits, shelf, wash, rest - wash


def special(rows, requests):
    """Fill from the shelf first. On a shortage trim leftovers in reverse order."""
    answers = []
    emit = answers.append
    for (_, _, size, qty, shelf, held, deadline, wash, release, van, arrival, partial) in rows:
        need = size * qty
        shelf -= held
        missing = need - shelf
        if missing <= 0:
            emit((qty, 0, need, 0, 0))
            continue
        if release > deadline:
            wash = 0
        if wash >= missing:
            emit((qty, 0, shelf, missing, 0))
            continue
        missing -= wash
        if arrival > deadline:
            van = 0
        if van >= missing:
            emit((qty, 0, shelf, wash, missing))
        elif not partial:
            emit((0, qty, 0, 0, 0))
        else:
            filled, excess = divmod(shelf + wash + van, size)
            if excess <= van:
                van -= excess
            elif excess <= van + wash:
                wash -= excess - van
                van = 0
            else:
                shelf = filled * size
                wash = van = 0
            emit((filled, qty - filled, shelf, wash, van))
    return tuple(answers)


def cases(seed):
    """Pair planned and last-minute orders against the same morning inventory."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    departments = []
    for department in range(1, 33):
        arrival = (15, 25, 40, 60, 90)[pick(5)]
        # Three common lines and four specialties. All stock is allocated
        # to the individual department, including its off-site supply.
        catalog = [(101, 1), (102, 2), (103, 4)]
        for j in range(4):
            catalog.append((1000 + 4 * department + j, (1, 2, 3, 4, 6)[pick(5)]))
        bins = []
        for product, size in catalog:
            shelf = pick(7 * size + 1)
            held = pick(min(shelf, 2 * size) + 1)
            wash = pick(3 * size + 1)
            release = (10, 20, 30, 45, 60, 90, 120)[pick(7)]
            van = pick(4 * size + 1)
            bins.append((department, product, size, shelf, held, wash, release, van, arrival))
        departments.append(bins)

    ordinary, adverse = [], []
    for _ in range(512):
        bins = departments[pick(len(departments))]
        line = pick(3) if pick(5) < 3 else 3 + pick(4)
        dept, product, size, shelf, held, wash, release, van, arrival = bins[line]
        qty = (1, 1, 1, 2, 2, 3, 4, 5)[pick(8)]
        lead = 45 + 15 * pick(9)
        rush_qty = qty + 1 + pick(4)
        rush_lead = 5 * pick(7)
        partial = pick(2)
        ordinary.append((dept, product, size, qty, shelf, held, lead,
                         wash, release, van, arrival, partial))
        adverse.append((dept, product, size, rush_qty, shelf, held, rush_lead,
                        wash, release, van, arrival, partial))

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
