"""Assess nominal attic insulation coverage against measured bag yields."""


def generate(seed, n):
    """Return surveys, single-batch stock lots and settling tests with the query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    # Use fixed integer steps for reproducible synthetic draws across interpreters.
    state = seed & 0xffff_ffff

    def draw(limit):
        nonlocal state
        state = (1_664_525 * state + 1_013_904_223) & 0xffff_ffff
        return (state * limit) >> 32

    surveys = []
    for home in range(n):
        area = 35 + draw(126)
        gap = 10 * (2 + draw(17))
        # Each square metre topped up by one millimetre takes one litre.
        surveys.append((home, area, gap, area * gap))

    batches = (n + 7) // 8
    ratings = []
    tests = []
    for batch in range(batches):
        rated = (240, 280, 300, 320, 360, 400)[draw(6)]
        ratings.append(rated)
        # Replicates share a manufacturing deviation but settle differently.
        offset = draw(25) - 12
        for run in range(min(3, n)):
            loose = rated + rated // 8 + offset + draw(11) - 5
            loss = rated // 8 + draw(15) - 7
            tests.append((batch, run, loose, loss))

    lots = []
    for lot in range(n):
        batch = lot % batches
        bags = 10 + draw(66)
        lots.append((lot, batch, bags, bags * ratings[batch]))

    # Screen by listed coverage before estimating the signed measured margin.
    need = ("*", ("col", 0, 1), ("col", 0, 2))
    yield_per_bag = ("-", ("col", 2, 2), ("col", 2, 3))
    margin = ("-", ("*", ("col", 1, 2), yield_per_bag), need)
    edges = ((0, 3, "<=", 3), (1, 1, "==", 0))
    return (tuple(surveys), tuple(lots), tuple(tests)), edges, 0, margin
