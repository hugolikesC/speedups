"""Exact printed length for one kit of every grandstand size."""


def solve(params):
    """Return millimetres of fascia for the complete order."""
    n = params["n"]
    pitch = params["pitch"]
    # Write one kit in the binomial basis and raise each index by one
    # to sum all sizes. Factor the resulting polynomial before dividing.
    pair = n * (n + 1)
    factor = pitch * (7 * n + 15 * params["seats"] - 4) + 30 * params["fold"]
    return pair * (pair * factor - pitch * (4 * n + 2)) // 60
