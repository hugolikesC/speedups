"""Gross cloth area for theatre curtain orders, in square millimetres."""


SOURCE = "sum(job[1] * panel[3] * layer[3] * (panel[2] + layer[1] + layer[2]) for job in jobs for panel in panels if panel[0] == job[0] for layer in layers if layer[0] == panel[1])"


def direct(data):
    jobs = data["jobs"]
    panels = data["panels"]
    layers = data["layers"]
    return sum(
        job[1] * panel[3] * layer[3] * (panel[2] + layer[1] + layer[2])
        for job in jobs
        for panel in panels if panel[0] == job[0]
        for layer in layers if layer[0] == panel[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 records per table")
    state = seed % (1 << 32)

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) % (1 << 32)
        return (state * limit) >> 32

    # Each construction specifies a face cloth and possibly a lining and
    # interlining, all bought in matching roll widths.
    layers = []
    styles = []
    widths = (1370, 1400, 1500, 1800, 2800, 3000)
    depths = (1, 2, 2, 2, 3)
    while len(layers) < n:
        style = len(styles) + 1
        styles.append(style)
        width = widths[draw(len(widths))]
        depth = min(n - len(layers), depths[draw(len(depths))])
        layers.append((style, 100 + 25 * draw(7), 150 + 25 * draw(7), width))
        if depth >= 2:
            layers.append((style, 75 + 25 * draw(3), -25 * (1 + draw(3)), width))
        if depth == 3:
            layers.append((style, 50, -100, width))

    # Use every construction, then fill recurring panel types from stock.
    stock = len(styles)
    while len(styles) < n:
        styles.append(1 + draw(stock))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        styles[i], styles[j] = styles[j], styles[i]

    panels = []
    design = 0
    while len(panels) < n:
        design += 1
        drop = 3500 + 50 * draw(141)
        remaining = n - len(panels)
        # Leave room for a pair on the next design, even at the end of a run.
        parts = remaining if remaining <= 5 else min(2 + draw(4), remaining - 2)
        for part in range(parts):
            # Main pair, side curtains and a possible short overhead border.
            height = drop if part != 2 else 600 + 50 * draw(25)
            strips = 2 * (2 + draw(5)) if part in (0, 2) else 2 * (1 + draw(3))
            panels.append((design, styles[len(panels)], height, strips))

    # Each design has an initial job. Later orders favour established designs.
    jobs = []
    for line in range(1, n + 1):
        pattern = line if line <= design else 1 + min(draw(design), draw(design))
        copies = (1, 1, 1, 1, 2, 2, 3)[draw(7)]
        jobs.append((pattern, copies, line, 1 + draw(240)))
    return {"jobs": tuple(jobs), "panels": tuple(panels), "layers": tuple(layers)}
