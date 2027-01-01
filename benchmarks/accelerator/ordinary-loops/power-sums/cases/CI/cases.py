"""Check local bindings and exceptions when only the final charge is needed.

The small and large calls use the same functions. An unused assignment still
runs on every visited position, including the last one, and never on an empty
range. All calculations and exceptions are local to a single call.
"""


def saved_power(start, stop, origin):
    """The saved sixth power must survive rebinding cube and cancel exactly."""
    total = 11
    for i in range(start, stop):
        cube = i**3
        saved = cube**2
        cube = (i - origin)**3
        unused = (i + origin)**3
        total += (saved - (i**2)**3 + cube**2)**2
    return total


def overwritten_charge(start, stop, pivot):
    """Overwriting the quotient cannot suppress a zero divisor at pivot."""
    total = -7
    for i in range(start, stop):
        part = (i + 5) // (i - pivot)
        part = (i + 1)**3
        total += (part**2)**2
    return total


def unused_cell(x0, x1, y0, y1, marker):
    """The diagonal x + y == marker fails even though no one reads spare."""
    total = 23
    for x in range(x0, x1):
        for y in range(y0, y1):
            spare = (x - y) % (x + y - marker)
            mixed = x**3 * y**3
            total -= mixed**2
    return total


def first_failure(n, limit, zero_at):
    """A negative shift wins a tie, but division can fail one visit earlier."""
    total = 0
    for i in range(n):
        amount = 1 << (limit - i)
        amount = i // (i - zero_at)
        amount = (i - 1)**2
        total += amount**3
    return total


def cases():
    return [
        # A degree-twelve charge after cancellation at large signed origins.
        (saved_power, (-10**15, -10**15 + 3, -10**15 + 1), {}),
        (saved_power, (10**15 - 384, 10**15), {"origin": 10**15 - 192}),
        (saved_power, (10**15 - 385, 10**15), {"origin": 10**15 - 192}),
        # The excluded stop can equal the pole. Admitting one more position
        # changes an ordinary result into an exception on the last visit.
        (overwritten_charge, (-5, -5, -5), {}),
        (overwritten_charge, (-6, -5, -5), {}),
        (overwritten_charge, (-6, -4, -5), {}),
        (overwritten_charge, (-389, -5), {"pivot": -5}),
        (overwritten_charge, (-389, -4), {"pivot": -5}),
        (overwritten_charge, (-389, -4), {"pivot": -4}),
        # Empty inner range, single cells, and 384 versus 400 visits.
        # Only the new upper corner (7, 12) can reach marker 19.
        (unused_cell, (0, 1500, 1, 1, 1), {}),
        (unused_cell, (-1, 0, 2, 3, 2), {}),
        (unused_cell, (-1, 0, 2, 3, 1), {}),
        (unused_cell, (-8, 8, -12, 12), {"marker": 19}),
        (unused_cell, (-8, 8, -12, 13), {"marker": 19}),
        (unused_cell, (-8, 8, -12, 13), {"marker": 20}),
        # Keep both statement order and iteration order across the cutoff.
        (first_failure, (2, 0, 1), {}),
        (first_failure, (2, 0, 0), {}),
        (first_failure, (384, 383, 384), {}),
        (first_failure, (385,), {"limit": 383, "zero_at": 384}),
        (first_failure, (385,), {"limit": 383, "zero_at": 383}),
    ]
