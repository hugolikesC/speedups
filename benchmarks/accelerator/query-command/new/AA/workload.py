"""Fabric required for a batch of festival flag string orders."""

SOURCE = "sum(order[1] * (order[2] * order[3] * line[2] + line[3]) * cut[1] * cut[2] * cut[3] for order in orders for line in designs if line[0] == order[0] for cut in cuts if cut[0] == line[1])"


def direct(data):
    orders = data["orders"]
    designs = data["designs"]
    cuts = data["cuts"]
    return sum(
        order[1] * (order[2] * order[3] * line[2] + line[3])
        * cut[1] * cut[2] * cut[3]
        for order in orders
        for line in designs if line[0] == order[0]
        for cut in cuts if cut[0] == line[1]
    )


def generate(seed, n):
    """Return three equally sized tables using a fixed 32-bit generator."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows")
    state = seed & 0xffffffff

    def draw(size):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * size) >> 32

    def shuffle(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    # Each design sells at least once. Further orders may repeat any design.
    design_count = (n + 3) // 4
    orders = [
        (i if i < design_count else draw(design_count),
         1 + draw(12), 1 + draw(4), 2 + draw(5))
        for i in range(n)
    ]

    # Each style has a face panel. Popular reinforced styles also need
    # two tabs, and appear in at least two positions across the catalogue.
    style_count = (3 * n + 4) // 5
    reinforced = n - style_count
    cuts = []
    for style in range(style_count):
        width = 120 + 10 * draw(13)
        height = 160 + 10 * draw(17)
        cuts.append((style, 1 + draw(2), width, height))
        if style < reinforced:
            cuts.append((style, 2, 30 + 5 * draw(5), 60 + 5 * draw(9)))

    # One row per position in a motif. Several colours can use the same cut.
    styles = shuffle(list(range(style_count)) + list(range(reinforced)))
    designs = [
        (i % design_count, style, 1 + draw(3), draw(3))
        for i, style in enumerate(styles)
    ]
    return {"orders": shuffle(orders), "designs": shuffle(designs), "cuts": shuffle(cuts)}
