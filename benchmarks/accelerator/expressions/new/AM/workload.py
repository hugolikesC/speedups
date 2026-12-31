"""Weekly pickup alternatives for a parcel consolidation centre."""


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("n must lie between 1 and 8192")

    # An integer recurrence keeps the same stream across Python versions.
    state = 1 + seed % 2_147_483_646

    def pick(width):
        nonlocal state
        state = 48_271 * state % 2_147_483_647
        return state % width

    # Each recurring run has a time of day and a typical journey to the hub.
    size = (n + 3) // 4
    run_count = (size + 6) // 7
    runs = []
    slots = []
    for run in range(run_count):
        close = 480 + 15 * pick(48)
        leave = close + 10 + 5 * pick(5)
        drive = 15 + pick(21) + (9 if 960 <= leave < 1110 else 0)
        runs.append(drive)
        for day in range(min(7, size - 7 * run)):
            base = 1440 * day
            slots.append((day + 1, base + close, base + leave, run))

    # A manifest travels intact. Its two lots finish packing at different times.
    batches = []
    for i in range(n):
        day = i % 7
        final = 1440 * day + (450 if i < 7 else 390 + 15 * pick(55))
        first = final - 15 * (1 + pick(6))
        batches.append((final, first, 1 + pick(30), 1 + pick(12)))

    # Replay observed delays together. A late departure can share a congested
    # journey with a longer queue for the intake scan.
    history = []
    for i in range((n + 1) // 2):
        run = i % run_count
        congestion = pick(4) if pick(5) == 0 else 0
        drift = pick(8) - 3 + 4 * congestion
        travel = runs[run] + pick(11) - 5 + 5 * congestion
        intake = 3 + pick(8) + 3 * congestion
        history.append((run, drift, travel, intake))

    # Only scans strictly before booking closes qualify. Observed delays
    # change the projected arrival, never the published booking cutoff.
    edges = ((0, 1, ">", 0), (0, 3, "==", 0))
    scan = ("+", ("+", ("col", 0, 2), ("col", 2, 1)),
            ("+", ("col", 2, 2), ("col", 2, 3)))
    early, late = ("col", 1, 2), ("col", 1, 3)
    ready = ("+", ("*", early, ("col", 1, 1)), ("*", late, ("col", 1, 0)))
    dwell = ("-", ("*", ("+", early, late), scan), ready)
    return (tuple(sorted(slots)), tuple(batches), tuple(history)), edges, 0, dwell
