"""Transfer film area quoted across sports kit orders and print options."""


SOURCE = "sum(((batch[2] + batch[3]) * mark[3] + roll[3]) * (mark[1] + 2 * roll[1]) * (mark[2] + 2 * roll[2]) for batch in orders for mark in layouts if mark[0] == batch[0] for roll in films if roll[0] != batch[1])"


def direct(data):
    orders = data["orders"]
    layouts = data["layouts"]
    films = data["films"]
    return sum(((batch[2] + batch[3]) * mark[3] + roll[3])
               * (mark[1] + 2 * roll[1]) * (mark[2] + 2 * roll[2])
               for batch in orders
               for mark in layouts if mark[0] == batch[0]
               for roll in films if roll[0] != batch[1])


def generate(seed, n):
    """Generate one size profile per roughly four available print layouts."""
    state = seed & 4294967295

    def pick(count):
        nonlocal state
        state = (1664525 * state + 1013904223) & 4294967295
        return (state * count) >> 32

    # Crest, back number, paired sleeves and shorts number.
    sizes = ((82, 90, 1), (170, 245, 1), (68, 52, 2), (80, 105, 1))
    profiles = (n + 3) // 4
    reductions = [2 * pick(8) for _ in range(profiles)]
    layouts = []
    for i in range(n):
        placement, profile = divmod(i, profiles)
        width, height, copies = sizes[placement]
        inset = reductions[profile]
        layouts.append((profile, width - inset, height - inset, copies))

    # Common colours appear more often. Adjacent entries always differ.
    palette = (0, 1, 0, 2, 1, 3, 0, 4, 1, 5, 6, 7)
    start = pick(len(palette))
    orders = []
    films = []
    for i in range(n):
        colour = palette[pick(len(palette))]
        orders.append((pick(profiles), colour, 6 + pick(19), pick(4)))
        shade = palette[(i + start) % len(palette)]
        films.append((shade, 2 + pick(5), 2 + pick(5), 1 + pick(3)))
    return {"orders": tuple(orders), "layouts": tuple(layouts), "films": tuple(films)}
