"""Electricity emissions across photobook production scenarios."""


SOURCE = "sum(hour[2] * (press[2] + dryer[1] + binder[1] + run[1] * (run[2] * (press[3] + dryer[2]) + binder[2])) for run in runs for press in presses if press[0] == run[0] for dryer in dryers if dryer[0] == press[1] for binder in binders if binder[0] >= run[2] for hour in gridhours)"


def direct(data):
    runs = data["runs"]
    presses = data["presses"]
    dryers = data["dryers"]
    binders = data["binders"]
    gridhours = data["gridhours"]
    return sum(
        hour[2] * (press[2] + dryer[1] + binder[1]
                   + run[1] * (run[2] * (press[3] + dryer[2]) + binder[2]))
        for run in runs
        for press in presses if press[0] == run[0]
        for dryer in dryers if dryer[0] == press[1]
        for binder in binders if binder[0] >= run[2]
        for hour in gridhours
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * bound) >> 64

    stocks = min(8, (n + 2) // 3)
    systems = min(4, (n + 3) // 4)
    stock_offset, system_offset = draw(stocks), draw(systems)

    def category(i, count, offset=0):
        # Two observations per catalogue entry when possible. Later
        # measurements favour the standard option, coded zero.
        if i < 2 * count:
            return (i + offset) % count
        return draw(count) if draw(4) else 0

    runs, presses, dryers, binders, gridhours = [], [], [], [], []
    for i in range(n):
        stock = category(i, stocks)
        copies = 1 + draw(6) if draw(5) else 7 + draw(54)
        sheets = 4 * (4 + draw(13))
        runs.append((stock, copies, sheets, i))

        paper = category(i, stocks, stock_offset)
        system = category(i, systems, system_offset)
        presses.append((paper, system, 140 + draw(460), 2 + paper // 3 + draw(3)))

        family = category(i, systems)
        dryers.append((family, 70 + 35 * family + draw(110), 1 + family + draw(2), i))

        capacity = (64, 24, 40, 32, 48)[i % 5]
        binders.append((capacity, 45 + 2 * capacity + draw(90), 5 + draw(16), i))

        # Hourly grid observations can be applied to any compatible run.
        day, hour = divmod(i, 24)
        clean_share = 120 + draw(501) + (180 if 9 <= hour <= 15 else 0)
        intensity = 40 + (1000 - clean_share) * (600 + draw(201)) // 1000
        gridhours.append((day, hour, intensity, clean_share))

    return {
        "runs": tuple(runs),
        "presses": tuple(presses),
        "dryers": tuple(dryers),
        "binders": tuple(binders),
        "gridhours": tuple(gridhours),
    }
