"""Count possible individual speaker checks at conference rehearsal desks."""

SOURCE = "sum(panel[1] * window[3] * (window[2] - panel[2] + 1) for panel in panels for window in windows if window[2] >= panel[2])"


def direct(data):
    panels = data["panels"]
    windows = data["windows"]
    return sum(
        panel[1] * window[3] * (window[2] - panel[2] + 1)
        for panel in panels
        for window in windows
        if window[2] >= panel[2]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows")

    state = seed % (1 << 64)

    def draw(options):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return options[(state * len(options)) >> 64]

    # Each programme block starts with slides and a demonstration.
    required = (5, 10, 15, 20, 30)
    mix = (1, 1, 2, 2, 2, 2, 3, 3, 4, 5)
    agenda = ((2,), (4, 5)) + (mix,) * 6
    panels = []
    for i in range(n):
        kind = draw(agenda[i % len(agenda)])
        speakers = draw((1, 1, 1, 1, 2, 2, 3, 4))
        panels.append((i + 1, speakers, required[kind - 1], kind))

    # An independent desk rota includes short breaks and longer lunch slots.
    rota = (
        (480, (10, 10, 15)),
        (535, (5,)),
        (590, (5, 10, 10)),
        (650, (10, 15)),
        (720, (20, 30, 30)),
        (810, (5, 10)),
        (875, (10, 10, 15)),
        (945, (15, 20)),
    )
    windows = []
    for i in range(n):
        opening, allowances = rota[i % len(rota)]
        windows.append((i + 1, opening, draw(allowances), draw((1, 1, 2, 2, 3))))
    return {"panels": tuple(panels), "windows": tuple(windows)}
