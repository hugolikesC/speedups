"""Advance the carton archive ledger using sums over intake months."""


def advance(state, ticks):
    """Return all five balances after the given number of monthly updates."""
    if ticks == 0:
        return tuple(state)

    benches, staged, stored, carton_months, charges_cents = state
    final_benches = benches + ticks
    final_staged = 24 * final_benches
    opening = stored + staged

    # The last intake is still staged. The previous intakes form an
    # arithmetic progression whose mean is 12 times the endpoint sum.
    earlier = ticks - 1
    endpoints = benches + final_benches
    transferred = 12 * earlier * endpoints

    # Intake j contributes for ticks - j months. Every opening carton
    # contributes for the full interval, including the first month.
    occupancy = ticks * (opening + 4 * earlier * (endpoints + benches + 1))
    fees = 75 * (transferred + final_staged) + 8 * occupancy
    return (final_benches, final_staged, opening + transferred,
            carton_months + occupancy, charges_cents + fees)
