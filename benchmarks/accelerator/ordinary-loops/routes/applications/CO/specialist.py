"""Exact warehouse crew bills from the finite differences of bookings."""


def total(n, depots, shifts, hours, adjustment, old_rate, new_rate, cutover):
    # Monthly bookings start at depots * shifts. The first increase is
    # depots + shifts + 1 and each later increase grows by two. Over m
    # months those three terms have multipliers m, C(m, 2) and C(m, 3).
    # Factor the resulting cubic and keep six times the count until billing.
    base = 6 * depots * shifts
    slope = 3 * (depots + shifts) - 1
    bookings6 = n * (base + (n - 1) * (slope + 2 * n))
    fixed = 180000 + adjustment
    if cutover >= n:
        return bookings6 * (fixed + hours * old_rate) // 6

    # Start with the new price and correct only the old-rate months.
    bill6 = bookings6 * (fixed + hours * new_rate)
    if cutover:
        early6 = cutover * (base + (cutover - 1) * (slope + 2 * cutover))
        bill6 += early6 * hours * (old_rate - new_rate)
    return bill6 // 6
