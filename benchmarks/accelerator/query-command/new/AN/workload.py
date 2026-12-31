"""Adhesive needed for trial runs of folding cartons on compatible setups."""


SOURCE = "sum((batch[2] + batch[3] + setup[1]) * (seam[1] - seam[2] - seam[3]) * setup[2] + setup[3] for batch in batches for seam in seams if seam[0] == batch[0] for setup in setups if setup[0] >= batch[1])"


def direct(data):
    batches = data["batches"]
    seams = data["seams"]
    setups = data["setups"]
    return sum(
        (batch[2] + batch[3] + setup[1]) * (seam[1] - seam[2] - seam[3]) * setup[2]
        + setup[3]
        for batch in batches
        for seam in seams
        if seam[0] == batch[0]
        for setup in setups
        if setup[0] >= batch[1]
    )


def generate(seed, n):
    """Build three independently shuffled lists of physical trial records."""
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % limit

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    # A side seam is standard. Some styles also have short glued flaps.
    seam_counts = (3, 1, 1, 2, 1, 4, 1, 1, 2, 1)
    designs = []
    seams = []
    while len(seams) < n:
        index = len(designs)
        style = 3000 + index
        width = 250 + 50 * draw(10)
        designs.append((style, width))
        count = min(seam_counts[index % len(seam_counts)], n - len(seams))
        for position in range(count):
            length = 80 + draw(221) if position == 0 else 25 + draw(56)
            seams.append((style, length, 2 + draw(6), 2 + draw(6)))

    # Repeat styles across sample batches. Nominal feed limits recur
    # across setups with different glue rates and priming amounts.
    capacities = (700, 450, 350, 550, 600, 400, 500, 650, 300, 550, 250)
    batches = []
    setups = []
    for i in range(n):
        style, width = designs[i % len(designs)]
        batches.append((style, width, 4 + draw(9), 1 + draw(4)))
        capacity = capacities[i % len(capacities)]
        setups.append((capacity, 1 + draw(6), 1 + draw(4), 100 + 25 * draw(28)))

    return {
        "batches": shuffled(batches),
        "seams": shuffled(seams),
        "setups": shuffled(setups),
    }
