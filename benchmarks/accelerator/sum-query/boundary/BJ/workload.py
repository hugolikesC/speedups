"""Count available routes from waiting jobs through renderers to printers."""

SOURCE = "sum((batch[2] - batch[3]) * (pool[2] - pool[3]) * (bank[2] - bank[3]) for pool in pools for bank in banks if bank[1] == pool[1] for batch in batches if batch[1] == pool[0])"


def direct(data):
    pools = data["pools"]
    banks = data["banks"]
    batches = data["batches"]
    return sum(
        (batch[2] - batch[3]) * (pool[2] - pool[3]) * (bank[2] - bank[3])
        for pool in pools
        for bank in banks if bank[1] == pool[1]
        for batch in batches if batch[1] == pool[0]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows in each table")

    state = seed & 2147483647

    def choose(bound):
        nonlocal state
        state = (1103515245 * state + 12345) & 2147483647
        return (state * bound) >> 31

    sites = (n + 3) // 4
    formats = (1, 1, 1, 1, 2, 2, 3, 4, 5, 6)
    capacities = (2, 3, 4, 4, 6, 8)
    pools = []
    banks = []
    batches = []
    for i in range(n):
        # Each site offers the common format. A second service group
        # covers another format when space permits. Larger sites take
        # a greater share of the remaining workers and printer banks.
        standard = i < 2 * sites
        if standard:
            profile = 1 if i < sites else 2
            pool_site = i if i < sites else i - sites
            bank_site = pool_site
        else:
            profile = formats[choose(len(formats))]
            pool_site = min(choose(sites), choose(sites))
            bank_site = min(choose(sites), choose(sites))

        workers = capacities[choose(len(capacities))]
        busy = choose(workers if standard else workers + 1)
        pools.append((profile, pool_site, workers, busy))

        printers = 1 + choose(5)
        offline = 0 if choose(4) else choose(printers if standard else printers + 1)
        banks.append((i + 1, bank_site, printers, offline))

        # Include a released batch of the common format per site in the
        # network-wide queue. Other batches can be fully held for review.
        language = 1 if i < sites else formats[choose(len(formats))]
        jobs = 1 + choose(10)
        held = 0 if i < sites else choose(min(jobs, 3) + 1)
        batches.append((i + 1, language, jobs, held))

    for table in (pools, banks, batches):
        for i in range(n - 1, 0, -1):
            j = choose(i + 1)
            table[i], table[j] = table[j], table[i]
    return {"pools": tuple(pools), "banks": tuple(banks), "batches": tuple(batches)}
