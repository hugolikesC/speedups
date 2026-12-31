"""Count terraced stairway labor using marked positions and two separators."""


def solve(params):
    """Return exact person-seconds for the supplied flights and labor rates."""
    n = params["n"]
    bedding = params["bedding"]
    climb = params["climb"]
    crossing = params["crossing"]

    # A tread is a pair of separators in n + 1 positions. Marking one
    # or two additional positions gives successive binomial coefficients.
    pairs = n * (n + 1) // 2
    triples = pairs * (n - 1) // 3
    fours = triples * (n - 2) // 4

    return (
        pairs * (2 * (bedding + climb) + crossing)
        + triples * (3 * bedding + 7 * (climb + crossing))
        + fours * (5 * climb + 7 * crossing)
    )
