"""Plan a print run of loose pages or folded booklets on one press."""

from random import Random


def compute(row):
    """Return columns, rows, quarter turn, padding, sheets and empty slots."""
    gap = row[7]
    mode = row[9]
    available_x = row[0] - 2 * row[2] + gap
    available_y = row[1] - 2 * row[3] + gap
    border = 2 * row[6] + gap
    trim_x = row[4]
    if mode == 2:
        trim_x *= 2  # A folded spread has one outer bleed on each edge.
    x = trim_x + border
    y = row[5] + border
    columns = available_x // x
    down = available_y // y
    capacity = columns * down
    turn = 0
    if row[8] and x != y:
        other_columns = available_x // y
        other_down = available_y // x
        other = other_columns * other_down
        if other > capacity:
            columns, down, capacity, turn = other_columns, other_down, other, 1
    if not capacity:
        return (0, 0, 0, 0, 0, 0)

    pages = row[10]
    copies = row[11]
    if mode == 0:
        pieces, padding = pages, 0
    else:
        faces = 1 << mode
        pieces = (pages + faces - 1) // faces
        padding = pieces * faces - pages
    runs = (copies + capacity - 1) // capacity
    return columns, down, turn, padding, runs * pieces, (runs * capacity - copies) * pieces


def special(rows, requests):
    """Cache the cut plan for each ticket format during this batch."""
    plans = {}
    output = []
    for ticket in rows:
        key = ticket[:10]
        plan = plans.get(key)
        if plan is None:
            w, h, side, end, a, b, bleed, gap, rotate, binding = key
            w += gap - 2 * side
            h += gap - 2 * end
            trim = gap + 2 * bleed
            a = (a + a if binding == 2 else a) + trim
            b += trim
            across, down = w // a, h // b
            count = across * down
            turned = 0
            if rotate:
                c, d = w // b, h // a
                if c * d > count:
                    across, down, count, turned = c, d, c * d, 1
            plan = across, down, turned, count, 1 << binding
            plans[key] = plan
        across, down, turned, count, faces = plan
        if count:
            pages, copies = ticket[10], ticket[11]
            pieces = (pages - 1) // faces + 1
            sheets = ((copies - 1) // count + 1) * pieces
            output.append((across, down, turned, pieces * faces - pages,
                           sheets, count * sheets - copies * pieces))
        else:
            output.append((0, 0, 0, 0, 0, 0))
    return tuple(output)


def cases(seed):
    """Twelve dispatch days, optionally with two extra runs of custom jobs."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def regular():
        kind = pick(10)
        if kind < 4:
            # Single-sided notices.
            size = (148, 210) if pick(3) else (210, 297)
            mode, pages = 0, 1 + pick(3)
        elif kind < 8:
            # Two-sided information sheets.
            size = (210, 297) if pick(3) else (105, 148)
            mode, pages = 1, 2 + pick(15)
        else:
            # Folded programs.
            size = (148, 210) if pick(2) else (105, 148)
            mode, pages = 2, 5 + pick(32)
        stock = (320, 450, 5, 8) if pick(4) else (450, 640, 7, 10)
        bleed = 3 if pick(2) else 0
        return (*stock, *size, bleed, 2, int(mode != 2), mode, pages, 12 + pick(240))

    def custom():
        # A rush shipment mixes unfamiliar trims, stocks and grain constraints.
        stock = ((320, 450), (330, 480), (450, 640), (500, 700))[pick(4)]
        mode = pick(3)
        width, height = 80 + pick(150), 100 + pick(210)
        pages = (1, 2, 5)[mode] + pick((6, 30, 56)[mode])
        return (*stock, 4 + pick(5), 6 + pick(7), width, height, 2 + pick(4),
                1 + pick(5), pick(2), mode, pages, 150 + pick(2200))

    days = tuple(tuple(regular() for _ in range(16 + pick(9))) for _ in range(12))
    ordinary = tuple(ticket for day in days for ticket in day)
    surge = []
    for i, day in enumerate(days):
        surge.extend(day)
        if i >= 10:
            surge.extend(custom() for _ in range(88 + pick(55)))
    return {"ordinary": (ordinary, ()), "adverse": (tuple(surge), ())}
