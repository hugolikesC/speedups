"""Total the margins of compatible weaving quotes for a batch of orders."""


SOURCE = "sum(job[0] * (job[1] - yarn[2] - coat[2] - draft[2] * loom[3]) - yarn[3] - coat[1] - loom[2] for job in orders for draft in drafts if draft[0] == job[2] for yarn in yarns if yarn[1] == draft[1] for coat in finishes if job[3] == coat[0] for loom in looms if draft[3] < loom[1])"


def direct(data):
    orders = data["orders"]
    drafts = data["drafts"]
    yarns = data["yarns"]
    finishes = data["finishes"]
    looms = data["looms"]
    return sum(
        job[0] * (job[1] - yarn[2] - coat[2] - draft[2] * loom[3])
        - yarn[3] - coat[1] - loom[2]
        for job in orders
        for draft in drafts if draft[0] == job[2]
        for yarn in yarns if yarn[1] == draft[1]
        for coat in finishes if job[3] == coat[0]
        for loom in looms if draft[3] < loom[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 rows per table")
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    patterns = (n + 1) // 2
    warps = (n + 2) // 3
    treatments = (n + 3) // 4
    cloth_widths = (150, 120, 175, 90, 160, 200, 140, 180, 210, 110)
    reed_widths = (240, 150, 180, 120, 180, 210, 160, 150)
    densities = tuple(12 + draw(22) for _ in range(patterns))
    orders, drafts, yarns, finishes, looms = [], [], [], [], []

    for i in range(n):
        # Each design has a first order. Reorders favour popular patterns.
        pattern = i if i < patterns else min(draw(patterns), draw(patterns))
        treatment = draw(treatments)
        orders.append((20 + 5 * draw(57), 620 + draw(661), pattern, treatment))

        # Draft variants share a warp width but allow different pick densities.
        style = i % patterns
        warp = style % warps
        width = cloth_widths[warp % len(cloth_widths)]
        drafts.append((style, warp, densities[style] + draw(4), width))

        # Supplier quotes have repeating specification keys and distinct IDs.
        spec = i % warps
        beam_width = cloth_widths[spec % len(cloth_widths)]
        yarns.append((10000 + i, spec, 2 * beam_width + draw(181), 850 + draw(2651)))
        finishes.append((i % treatments, 350 + draw(2201), 45 + draw(136), 20000 + i))

        # Each available machine bid includes setup and a rate per hundred picks.
        reed = reed_widths[i % len(reed_widths)]
        looms.append((30000 + i, reed, 1800 + draw(4801), 4 + draw(11)))

    return {
        "orders": tuple(orders),
        "drafts": tuple(drafts),
        "yarns": tuple(yarns),
        "finishes": tuple(finishes),
        "looms": tuple(looms),
    }
