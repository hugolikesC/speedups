"""Compare compatible material quotes for framing a collection of prints."""


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 prints")

    # Use integer scaling of a 32-bit linear congruential sequence.
    state = seed & 0xFFFFFFFF

    def pick(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    profiles = (n + 3) // 4
    finishes = (profiles + 3) // 4
    sizes = ((180, 240), (210, 297), (240, 300), (300, 400),
             (297, 420), (400, 500), (420, 594), (500, 700))

    # Each collection has a preferred format and one specified finish.
    prints = []
    for i in range(n):
        if i % 12 == 0:
            finish = pick(finishes)
            preferred = sizes[pick(len(sizes))]
        width, height = preferred if pick(4) else sizes[pick(len(sizes))]
        prints.append((width, height, 1 + i // 12, finish))

    # Finish, outward extension per side, usable depth, product number.
    rails = tuple(
        (i % finishes, 10 + pick(31), 6 + 3 * pick(4), 1000 + i)
        for i in range(profiles)
    )

    # Each product has a standing offer. Further bids vary by product.
    bids = []
    for i in range((n + 1) // 2):
        _, extension, depth, sku = rails[i if i < profiles else pick(profiles)]
        rate = 220 + 24 * extension + 18 * depth + pick(450)
        bids.append((2 + pick(5), rate, sku, 55 + pick(175)))

    # A basic panel pack fits every profile. Thicker options may not fit.
    packs = []
    for i in range((n + 15) // 16):
        glass = 2 if i == 0 else 2 + pick(3)
        board = 3 if i == 0 else 2 + pick(9)
        packs.append((glass * 950 + pick(1800), board * 150 + pick(600),
                      25 + pick(125), glass + board + 1))

    tables = (tuple(prints), rails, tuple(bids), tuple(packs))
    edges = ((0, 3, "==", 0), (1, 3, "==", 2), (1, 2, ">=", 3))

    width, height = ("col", 0, 0), ("col", 0, 1)
    extension = ("col", 1, 1)
    trim, rate, fittings = ("col", 2, 0), ("col", 2, 1), ("col", 2, 3)
    glass_rate, board_rate, pads = ("col", 3, 0), ("col", 3, 1), ("col", 3, 2)

    perimeter = ("*", 2, ("+", width, height))
    extra = ("*", 4, ("+", ("*", 2, extension), trim))
    rails_cost = ("*", ("+", perimeter, extra), ("*", rate, 1000))
    panels_cost = ("*", ("*", width, height), ("+", glass_rate, board_rate))
    supplies = ("*", 1000000, ("+", fittings, pads))
    return tables, edges, 2, ("+", rails_cost, ("+", panels_cost, supplies))
