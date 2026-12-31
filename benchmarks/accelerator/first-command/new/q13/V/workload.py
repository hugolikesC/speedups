"""Count possible single-cake packings across inspected bakery stock."""


SOURCE = "sum((bake[1] * bake[2] - bake[3]) * (lot[1] * lot[2] - lot[3]) for bake in bakes for lot in cartons if lot[0] > bake[0])"


def direct(data):
    bakes = data["bakes"]
    cartons = data["cartons"]
    return sum(
        (bake[1] * bake[2] - bake[3]) * (lot[1] * lot[2] - lot[3])
        for bake in bakes
        for lot in cartons
        if lot[0] > bake[0]
    )


def generate(seed, n):
    # Park-Miller recurrence with an integral seed and a nonzero state.
    state = 1 + seed % 2147483646

    def pick(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    # A production shift has a glazed run and a taller, piped run.
    # Each carton delivery includes both shallow and deep stock.
    heights = ((50, 55, 55, 60, 60, 60, 65), (65, 70, 70, 75, 75, 80, 85, 90))
    depths = ((55, 60, 60, 65, 65, 70), (75, 80, 80, 85, 90, 95))
    bakes = []
    cartons = []
    for i in range(n):
        if i % 2 == 0:
            finish = pick(2)
            style = pick(2)
        else:
            finish = 1 - finish
            style = 1 - style

        sizes = heights[finish]
        height = sizes[pick(len(sizes))]
        trays = 2 + pick(15)
        per_tray = (6, 12, 12)[pick(3)]
        rejects = pick(1 + trays * per_tray // 20)
        bakes.append((height, trays, per_tray, rejects))

        sizes = depths[style]
        depth = sizes[pick(len(sizes))]
        sleeves = 2 + pick(11)
        per_sleeve = (10, 20, 25)[pick(3)]
        damaged = pick(1 + sleeves * per_sleeve // 50)
        cartons.append((depth, sleeves, per_sleeve, damaged))

    return {"bakes": tuple(bakes), "cartons": tuple(cartons)}
