"""Cut length in millimetres for a suspended ribbon lattice."""


def solve(params):
    """Count strips and pairs of strips at the same attachment."""
    n = params["n"]
    wrap_and_tails = params["wrap"] + 2 * params["drop"]
    square = n * n
    pairs = (square - n) // 2
    triples = pairs * (n + 1) // 3

    # Each level has n cubed strips. Each lower/higher level pair adds
    # one rise to both tails of every strip in the higher level.
    common = n * wrap_and_tails + 2 * pairs * params["rise"]

    # Per level, one row strip paired with one column strip contributes
    # pairs squared. Each axis also pairs strips among themselves and
    # with the original strip, giving n choices times C(n+1, 3).
    together = pairs * pairs + 2 * n * triples
    return n * (square * common + 2 * params["stagger"] * together)
