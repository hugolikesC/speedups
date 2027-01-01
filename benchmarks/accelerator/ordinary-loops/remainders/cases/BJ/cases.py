"""Equal numeric arguments can differ as range bounds and remainder operands."""


def slot_charge(n, step, phase, period, fee):
    """A zero fee still requires a valid divisor once the loop starts."""
    return sum(((step * i + phase) % period) * fee for i in range(n))


def early_bonus(n, period, cutoff, points):
    """A float award changes the result type only if a shift qualifies."""
    total = 0
    for i in range(n):
        if i % period < cutoff:
            total += points
    return total


def crate_numbers(n, first, size, slot):
    """A float slot can preserve an integer sum while a float size changes it."""
    return sum((i + first) // size + 1 for i in range(n)
               if (i + first) % size == slot)


def cases():
    """Distinguish boolean indices, invalid float bounds and lazy arithmetic."""
    for n in (0, False, 0.0, 1, True, 1.0, 8, 8.0):
        yield slot_charge, (n, 1, -2, 5, 3), {}

    for divisor in (1, True, 1.0, 0, False, -0.0):
        for n in (False, True):
            yield slot_charge, (n, 1, 0, divisor, False), {}
    for n in (0.0, 1.0):
        yield slot_charge, (n, 1, 0, False, 0), {}

    for step, phase in ((1, -2), (True, -2), (1.0, -2), (1, -2.0), (-0.5, True)):
        yield slot_charge, (17, step, phase), {"period": 5, "fee": 2}

    for cutoff in (False, 0.0, True, 1.0, 1.0000000000000002, 1.5):
        yield early_bonus, (13, 4, cutoff), {"points": 2.0}
    for points in (1, True, 1.0, False, 0.0):
        yield early_bonus, (11, 3, 1, points), {}

    for first, size, slot in (
        (1, 4, 1), (True, 4, True), (1, 4, 1.0), (1.0, 4, 1),
        (1, 4.0, 1), (1, 4, 0.9999999999999999), (0.5, 4, 0.5),
    ):
        yield crate_numbers, (23, first, size), {"slot": slot}

    for period in (7, 7.0):
        yield slot_charge, (503, -3, 2, period, 2), {}
    for points in (False, 0.0):
        yield early_bonus, (617, 7, True, points), {}
