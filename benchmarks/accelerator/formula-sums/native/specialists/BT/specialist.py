"""Count meal-minutes from a repeating arithmetic progression.

The first batch completes at minute cycle - phase. Each batch covers one
cycle of orders, so every completion leaves the same surplus, rate * phase
minus booked. It falls by rate each minute. The number of strictly positive
terms is the surplus divided by rate, rounded up. This simplifies to phase
minus booked // rate, even when the balance reaches exactly zero.

This constant-work calculation relies on a positive fixed rate, a batch
of cycle * rate meals, and the opening orders and phase in the given ranges.
"""


def total(params) -> int:
    cycle = params["cycle"]
    phase = params["phase"]
    minutes = params["n"] - (cycle - phase)
    if minutes <= 0:
        return 0

    rate = params["rate"]
    booked = params["booked"]
    active = phase - booked // rate

    # Twice the sum of k positive balances is k * (base - rate * k).
    base = 2 * (phase * rate - booked) + rate
    if minutes <= active:
        return minutes * (base - rate * minutes) // 2

    full, tail = divmod(minutes, cycle)
    twice_per_cycle = active * (base - rate * active)
    if tail >= active:
        return (full + 1) * twice_per_cycle // 2
    return (full * twice_per_cycle + tail * (base - rate * tail)) // 2
