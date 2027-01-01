"""Exact sorting time for consecutive square apple trays."""

from math import isqrt


def total(params) -> int:
    """Sum the hand and conveyor times with a fixed number of operations.

    For positive widths and a nonnegative fruit limit, the integer square
    root is the largest width that fits. For k > 0 consecutive widths with
    endpoint sum s, the mean is s/2 and the variance is (k**2 - 1)/12.
    Their sum of squares is therefore k * (3*s**2 + k**2 - 1) / 12.
    The factor k also gives zero for an empty hand run.
    The conveyor charges a fixed setup per tray and a constant per row,
    so its only variable cost uses the sum of an arithmetic progression.
    """
    first = params["side"]
    stop = first + params["n"]
    cut = isqrt(params["limit"]) + 1
    if cut > stop:
        cut = stop
    elif cut < first:
        cut = first

    # Hand widths run from first through cut - 1, including exact fits.
    k = cut - first
    s = first + cut - 1
    apples = k * (3 * s * s + k * k - 1) // 12

    # Conveyor widths run from cut through stop - 1.
    trays = stop - cut
    rows = trays * (cut + stop - 1) // 2
    return apples * params["hand"] + trays * params["setup"] + rows * params["feed"]
