"""Exact seasonal opening targets for the supplied retail calendar."""

from math import isqrt


def solve(params):
    """Total planned case-weeks for one generated season."""
    n = params["n"]
    if not n:
        return 0

    # In weeks relative to the peak, each tier covers |x| < its cutoff.
    # Only the busy predicate admits its exact radius.
    trend = params["trend"]
    peak = trend // 2
    square = peak * peak
    outer = isqrt(square + params["busy_c"]) + 1
    inner = isqrt(square + params["rush_c"])
    usual = params["usual"]
    busy = params["busy"]
    rush = params["rush"]
    seasonal = busy - usual
    surge = rush - busy
    demand = n * usual + (2 * outer - 1) * seasonal + (2 * inner - 1) * surge

    # The delay discriminant is the squared separation of its endpoints.
    # Reflect its midpoint to the right of the peak without changing demand.
    b = params["delay_b"]
    separation = isqrt(b * b - 4 * params["delay_c"])
    start = (abs(b + trend) - separation) // 2
    length = separation + 1
    stop = start + length

    # The delay is shorter than twice the rush radius in endpoint distance.
    # Thus start > -inner, and only the two descending steps can be crossed.
    if start >= outer:
        delayed = usual * length
    elif stop <= inner:
        delayed = rush * length
    else:
        # Sum the busy rate, correcting its two ends by the changes in
        # the linear cumulative demand at the rush and busy cutoffs.
        delayed = busy * length
        if start < inner:
            delayed += (inner - start) * surge
        if stop > outer:
            delayed -= (stop - outer) * seasonal

    return params["cover"] * demand + params["extra"] * delayed
