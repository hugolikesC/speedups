"""Estimate edge trim from alternative cutting plans for umbrella samples."""

SOURCE = "sum((bolt[0] - layout[1]) * layout[2] * job[1] * (bolt[2] + finish[1]) for job in trials for layout in layouts if layout[0] == job[0] for bolt in rolls if bolt[0] >= layout[1] for finish in coatings if finish[0] == bolt[1])"


def direct(data):
    trials = data["trials"]
    layouts = data["layouts"]
    rolls = data["rolls"]
    coatings = data["coatings"]
    return sum(
        (bolt[0] - layout[1]) * layout[2] * job[1] * (bolt[2] + finish[1])
        for job in trials
        for layout in layouts if layout[0] == job[0]
        for bolt in rolls if bolt[0] >= layout[1]
        for finish in coatings if finish[0] == bolt[1]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows per table")
    if type(seed) is not int:
        raise TypeError("expected an integer seed")

    # Keep every choice independent of the host's random library.
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]

    # Each nominal rectangle holds one complete set of canopy pieces.
    sizes = ((1120, 1020), (1200, 1120), (1280, 1260), (1350, 1340), (1400, 1450))
    models = max(1, n // 4)
    patterns = [sizes[draw(len(sizes))] for _ in range(models)]
    quantities = (1, 2, 2, 3, 4, 6)
    stock = (1550, 1250, 1400, 1500, 1350, 1450, 1400, 1500)
    widths = [stock[i % len(stock)] for i in range(n)]
    shuffle(widths)
    weaves = min(24, max(1, n // 3))
    basis = [45 + 2 * draw(24) for _ in range(weaves)]

    trials, layouts, rolls, coatings = [], [], [], []
    for i in range(n):
        model = i % models
        # Give each model repeat business, then favour the popular styles.
        requested = model if i < 2 * models else min(draw(models), draw(models))
        trials.append((requested, quantities[draw(len(quantities))], draw(8), i + 1))

        # A wider cutting layout can use a shorter length of cloth.
        base, length = patterns[model]
        width = base + 50 * ((i // models) % 4)
        area = base * (length + draw(25))
        advance = (area + width - 1) // width
        layouts.append((model, width, advance, i + 1))

        weave = i % weaves
        rolls.append((widths[i], weave, basis[weave] + draw(5) - 2, i + 1))
        coatings.append((weave, 5 + draw(19), draw(32), i + 1))

    data = {}
    for name, records in (("trials", trials), ("layouts", layouts),
                          ("rolls", rolls), ("coatings", coatings)):
        shuffle(records)
        data[name] = tuple(records)
    return data
