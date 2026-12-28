"""Print shelf capacities and stacking directions for a carton restock."""

from itertools import permutations


def label():
    return "Carton packing plans for coded shelves"


def unique(seed, n):
    # Each address has a shelf opening and a replenishment carton model.
    shelves = ("900x400x350", "900x500x450", "1200x600x500",
               "1000x450x400", "1200x500x380", "750x350x300")
    cartons = (
        "300x200x150/F", "240x180x160/R", "480x320x220/U",
        "420x300x360/R", "300x250x150/F", "600x300x160/R",
        "250x250x400/U", "650x350x220/F", "200x200x400/R",
        "500x380x270/U", "420x240x200/R", "700x440x320/R",
    )
    rows = []
    for i in range(n):
        # An odd step visits every address in the 8192-slot building.
        address = (seed + i * (129 + 2 * seed)) % 8192
        rack, level = divmod(address, 4)
        aisle_id, bay = divmod(rack, 32)
        zone, aisle = divmod(aisle_id, 16)
        slot = f"{chr(65 + zone)}{aisle + 1:02d}-{bay + 1:03d}-{chr(65 + level)}"
        shelf = shelves[(zone + aisle + level + seed // 8192) % len(shelves)]
        model = (bay // 2 + 3 * level + zone + seed + seed // 16384) % len(cartons)
        rows.append(f"{slot}/{shelf}/{cartons[model]}")
    return tuple(rows)


def convert(item):
    slot, opening, carton, rule = item.split("/")
    width, depth, height = map(int, opening.split("x"))
    a, b, c = map(int, carton.split("x"))
    if rule == "F":
        choices = ((a, b, c),)
    elif rule == "U":
        choices = ((a, b, c), (b, a, c))
    else:
        choices = permutations((a, b, c))

    capacity = 0
    for w, d, h in choices:
        across, back, layers = width // w, depth // d, height // h
        count = across * back * layers
        if count > capacity:
            capacity = count
            grid = across, back, layers
            oriented = w, d, h
    if not capacity:
        return slot + "/HOLD"
    x, y, z = grid
    w, d, h = oriented
    return f"{slot}/{capacity}/{x}x{y}x{z}/{w}x{d}x{h}"


def fast(items):
    if len(items) < 2:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (convert(items[0]),) * len(items)

    # The first ten characters are the address and its separator.
    rows = dict.fromkeys(items)
    plans = {}
    for row in rows:
        spec = row[10:]
        plan = plans.get(spec)
        if plan is None:
            result = convert(row)
            plans[spec] = result[10:]
        else:
            result = row[:10] + plan
        rows[row] = result
    if len(rows) == len(items):
        return tuple(rows.values())
    return tuple(map(rows.__getitem__, items))
