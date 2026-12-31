"""Estimate serial bench time for loop pedal bank restore tests."""

SOURCE = "sum(job[1] * (pedal[1] + pedal[2] * bank[2] + pedal[3] * bank[3] + job[2] + job[3]) for job in jobs for bank in banks if bank[0] == job[0] for pedal in pedals if pedal[0] >= bank[1])"


def direct(data):
    jobs = data["jobs"]
    banks = data["banks"]
    pedals = data["pedals"]
    return sum(
        job[1] * (pedal[1] + pedal[2] * bank[2] + pedal[3] * bank[3] + job[2] + job[3])
        for job in jobs
        for bank in banks if bank[0] == job[0]
        for pedal in pedals if pedal[0] >= bank[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 rows")
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    families = max(1, n // 4)
    capacities = (2, 2, 2, 2, 3, 3, 4, 4, 6)
    jobs, banks, pedals = [], [], []
    for i in range(n):
        # Lower numbered collections receive more test requests.
        family = min(draw(families), draw(families))
        jobs.append((family, 1 + draw(4), 1000 * (1 + draw(8)), 100 + draw(701)))

        # Each collection has compact and expanded arrangements.
        variant, collection = divmod(i, families)
        tracks = 1 + draw(2) if variant < 2 else 3 + draw(4)
        clips = tracks * (1 + draw(8))
        seconds = clips * (2 + draw(23))
        banks.append((collection, tracks, clips, seconds))

        capacity = capacities[draw(len(capacities))]
        pedals.append((capacity, 80 + draw(221), 5 + draw(26), 2 + draw(12)))

    return {"jobs": tuple(jobs), "banks": tuple(banks), "pedals": tuple(pedals)}
