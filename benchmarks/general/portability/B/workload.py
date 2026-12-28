"""Resolve the preferred catalog photo for each product placement."""

from random import Random


def project(row):
    """Stock numbers are global. File numbers are local to each department."""
    return row[2]


def special(rows, requests):
    """Keep only the first photo position for each requested stock number."""
    pending = set(requests)
    found = {}
    for i, row in enumerate(rows):
        stock = row[2]
        if stock in pending:
            found[stock] = i
            pending.remove(stock)
            if not pending:
                break
    return tuple(found.get(stock, -1) for stock in requests)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        # Use the stable random() stream and scale its 53 bits with integers.
        return (int(rng.random() * (1 << 53)) * limit) >> 53

    def mix(items):
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]

    issued = set()

    def new_stock():
        number = 10_000_000 + draw(90_000_000)
        while number in issued:
            number = 10_000_000 + draw(90_000_000)
        issued.add(number)
        return number

    # The product roster is shared by the photo desk and the layout editor.
    departments = tuple(tuple(new_stock() for _ in range(8 + draw(9)))
                        for _ in range(36))
    photos = []
    for department, products in enumerate(departments, 1):
        number = 0
        for view in (0, 1):
            for position, stock in enumerate(products):
                # Each section opener has a detail shot. Other details are optional.
                if view and position and draw(4):
                    continue
                number += 1
                long_side = 400 * (4 + draw(9))
                short_side = long_side * 3 // 4
                width, height = ((long_side, short_side), (short_side, long_side),
                                 (long_side, long_side))[draw(3)]
                photos.append((department, number, stock, view, width, height))
    rows = tuple(photos)

    # A catalog proof has one selection per department, three featured products
    # reused in two more places each, and two listings still awaiting photography.
    placements = [products[draw(len(products))] for products in departments]
    mix(placements)
    placements.extend(placements[:3] * 2)
    placements.extend((new_stock(), new_stock()))
    mix(placements)

    # A proof of the opening section uses only its own products plus one new item.
    front = departments[0]
    opening = (front[0], front[1]) + front + (front[0], new_stock())
    return {"ordinary": (rows, tuple(placements)), "adverse": (rows, opening)}
