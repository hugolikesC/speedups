"""Assess production time available for bookbinding lots across a network."""


def generate(seed, n):
    """Return a booking enquiry for n separate print runs."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Specify the integer recurrence so the generated data is reproducible.
    state = 1 + seed % 2_147_483_646

    def choose(options):
        nonlocal state
        state = (state * 48271) % 2_147_483_647
        return options[state % len(options)]

    title_ids = range((n + 3) // 4)
    line_ids = range((n + 31) // 32)
    editions = []
    for title in title_ids:
        sections = choose(range(6, 57))
        paper_microns = choose((80, 90, 100, 100, 110, 125, 140))
        # Each 16-page section adds eight leaves. Allow 1 mm for the cover.
        spine = 1 + (8 * sections * paper_microns + 999) // 1000
        flaps = choose((0, 0, 0, 1))
        preparation = 6 + sections // 5 + 7 * flaps
        extra_ticks = spine // 12 + 4 * flaps
        editions.append((preparation, title, extra_ticks, spine))

    # Newest request first. A spoiled book consumes a binding cycle too.
    runs = []
    for number in range(n, 0, -1):
        copies = choose((250, 500, 750, 1000, 1000, 1500, 2000, 2500,
                         3000, 4000, 5000, 6000, 8000, 12000))
        allowance = 5 + (copies * choose((1, 2, 3)) + 99) // 100
        runs.append((choose(title_ids), copies, allowance, number))

    # Maximum thickness, base cycle in tenths of a second, line ID, tooling minutes.
    models = ((24, 12, 7), (30, 18, 6), (35, 15, 9), (40, 22, 8),
              (45, 17, 12), (50, 26, 10), (55, 24, 14), (60, 32, 16))
    lines = []
    for line in line_ids:
        limit, cycle, tooling = choose(models)
        lines.append((limit, cycle, line, tooling))

    # Repeated shifts on a line are separate offers, even with identical hours.
    openings = []
    for i in range((n + 1) // 2):
        minutes = choose((90, 120, 180, 240, 240, 300, 360, 480))
        stop = choose((0, 0, 0, 10, 15, 20))
        cleanup = choose((5, 10, 10, 15))
        openings.append((stop, i % len(lines), minutes, cleanup))

    tables = (tuple(runs), tuple(editions), tuple(lines), tuple(openings))
    edges = ((0, 0, "==", 1), (1, 3, "<=", 0), (2, 2, "==", 1))
    copies = ("+", ("col", 0, 1), ("col", 0, 2))
    cycle = ("+", ("col", 2, 1), ("col", 1, 2))
    setup = ("+", ("col", 1, 0), ("col", 2, 3))
    losses = ("+", ("col", 3, 0), ("col", 3, 3))
    net = ("-", ("col", 3, 2), ("+", setup, losses))
    slack = ("-", ("*", 600, net), ("*", copies, cycle))
    return tables, edges, 3, slack
