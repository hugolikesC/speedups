"""Forecast paper use for cartons on repeating pallet and repacking lists."""


def generate(seed, n, m, horizon):
    """Build station programs and groups of forecasts from saved positions."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported size or forecast horizon")

    state = seed
    modulus = 1 << 64

    def draw(stop):
        # One fixed state update for every draw, independent of stop.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % modulus
        return state * stop // modulus

    pallet_sizes = (12, 16, 20, 24, 30, 36, 40, 48, 60, 72, 80, 96, 120)
    roll_widths = (300, 375, 400, 450)
    cut_lengths = (0, 250, 400, 500, 600, 700, 800, 1000, 1250, 1500)
    nxt = list(range(1, n + 1))
    cost = []
    heads = []

    def add_list(count, resume, width):
        # Consecutive cartons of the same product use one dispensing recipe.
        heads.append(len(cost))
        end = len(cost) + count
        nxt[end - 1] = resume
        while len(cost) < end:
            copies = min(end - len(cost), 1 + draw(6))
            length = cut_lengths[draw(len(cut_lengths))]
            cost.extend([width * length - 180000] * copies)

    while len(cost) < n:
        base = len(cost)
        width = roll_widths[draw(len(roll_widths))]
        routine = min(n - base, pallet_sizes[draw(len(pallet_sizes))])
        add_list(routine, base, width)
        # A repacking list returns to an interrupted carton at this station.
        # Another list can interrupt a repacking run as well.
        for _ in range(draw(4)):
            if len(cost) == n:
                break
            resume = base + draw(len(cost) - base)
            add_list(min(n - len(cost), 1 + draw(12)), resume, width)

    low = horizon // 2
    span = horizon - low + 1
    queries = []
    while len(queries) < m:
        # Compare several planning windows from the same saved carton.
        start = heads[draw(len(heads))] if draw(4) == 0 else draw(n)
        batch = min(m - len(queries), 1 + draw(4))
        for _ in range(batch):
            steps = low + draw(span)
            queries.append((start, steps if queries else horizon))

    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Advance one carton per step, charging the departing state."""
    answers = []
    append = answers.append
    for current, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[current]
            current = nxt[current]
        append((current, total))
    return tuple(answers)
