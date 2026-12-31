"""Gross receipts in cents for the fixed kayak return tariff."""

from math import isqrt


def solve(params):
    n = params["n"]
    if n == 0:
        return 0

    capacity = params["capacity"]
    held = params["held"]
    entry = params["entry"]
    rate = params["rate"]
    premium = params["premium"]

    # The tour polynomial is monic and both roots are included. Their
    # sum gives twice the mean index, even for coincident roots.
    tour_sum = -params["tour_b"]
    tour_gap = isqrt(tour_sum * tour_sum - 4 * params["tour_c"])
    tour_start = (tour_sum - tour_gap) // 2
    tour_count = tour_gap + 1
    tour_stop = tour_start + tour_count

    # The peak polynomial has leading coefficient -1. Both roots are
    # excluded, and the upper one is the first slot after the peak.
    peak_sum = params["peak_b"]
    peak_gap = isqrt(peak_sum * peak_sum + 4 * params["peak_c"])
    peak_stop = (peak_sum + peak_gap) // 2
    common = min(tour_stop, peak_stop) - tour_start

    # Start with the entire dock, then remove reserved positions. The
    # linear part is summed as count times the mean of the endpoint fees.
    full = capacity * n * (2 * entry + (n + 1) * rate)
    reserved = held * tour_count * (2 * entry + (tour_sum + 2) * rate)
    total = (full - reserved) // 2
    total += premium * (capacity * (peak_gap - 1) - held * common)

    # The handover is a double root no earlier than either window's
    # start. Remove just what that slot contributed, unless it is past n-1.
    pause = -params["pause_b"] // 2
    if pause < n:
        seats = capacity - held if pause < tour_stop else capacity
        fee = entry + (pause + 1) * rate
        if pause < peak_stop:
            fee += premium
        total -= seats * fee
    return total
