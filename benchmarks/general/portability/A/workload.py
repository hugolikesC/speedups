"""Plan transfers from departmental backrooms to their picking shelves."""

from random import Random


def compute(row):
    """Return full cartons, individual units and unmet requested units."""
    projected = row[2] + row[3]
    if projected > row[4]:
        return (0, 0, 0)

    need = row[5] - projected
    free = row[6] - row[7]
    if not free:
        return (0, 0, need)

    pick = need if need <= free else free
    cartons, loose = divmod(pick, row[8])
    if loose and not row[9]:
        return (cartons, 0, need - pick + loose)
    return (cartons, loose, need - pick)


def special(rows, requests):
    """Plan the whole sheet in one pass, unpacking each record directly."""
    sheet = []
    add = sheet.append
    for _, _, shelf, inbound, trigger, target, stock, held, pack, split in rows:
        projected = shelf + inbound
        if projected > trigger:
            add((0, 0, 0))
            continue
        need = target - projected
        available = stock - held
        if available >= need:
            cartons, loose = divmod(need, pack)
            short = 0
        else:
            cartons, loose = divmod(available, pack)
            short = need - available
        if not split:
            short += loose
            loose = 0
        add((cartons, loose, short))
    return tuple(sheet)


def cases(seed):
    """Generate two inventory scenarios with the same layout."""
    draw = Random(seed).random
    ordinary = []
    adverse = []
    for department in range(1, 65):
        usage = 1 + int(3 * draw())
        for item, pack in enumerate((4, 6, 8, 10, 12, 24), 1):
            split = int(item not in (2, 5))
            trigger = pack * (usage + int(2 * draw()))
            target = trigger + pack * (2 + int(3 * draw()))

            # For sealed goods the backroom books only complete cartons.
            unit = 1 if split else pack
            stock = unit * int((1 + 7 * pack // unit) * draw())
            held = 0
            if draw() < 0.3:
                held = unit * int((1 + min(stock, 2 * pack) // unit) * draw())

            shelf = int((target + 1) * draw())
            inbound = pack if shelf + pack <= target and draw() < 0.15 else 0
            low_shelf = int((trigger + 1) * draw())
            policy = (trigger, target, stock, held, pack, split)
            ordinary.append((department, item, shelf, inbound) + policy)
            adverse.append((department, item, low_shelf, 0) + policy)
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
