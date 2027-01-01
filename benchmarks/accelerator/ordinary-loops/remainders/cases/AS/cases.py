"""A changing cycle length can alter a sum or cause a late division by zero."""


def fixed_cycle(n, period):
    """Control with one divisor for every reading."""
    return sum((4 * i - 7) % period for i in range(n))


def resize_after(n, period, change):
    """A zero reached after the last reading is never used."""
    total = 0
    for i in range(n):
        total += (4 * i - 7) % period
        period += change
    return total


def resize_before(n, period, change, window):
    """The first window test already uses the adjusted period."""
    total = 0
    for i in range(n):
        period += change
        if (4 * i - 7) % period < window:
            total += i + 1
    return total


def switch_cycle(n, period, at, replacement):
    """Only the readings at or after the scheduled switch see its value."""
    total = 0
    for i in range(n):
        if i == at:
            period = replacement
        total += (4 * i - 7) % period
    return total


def log_phases(n, period, change, history):
    """If a later reading fails, earlier phases must remain in the log."""
    total = 0
    for i in range(n):
        phase = (4 * i - 7) % period
        history.append(phase)
        total += phase
        period += change
    return total


def cases():
    yield fixed_cycle, (0, 0), {}
    yield fixed_cycle, (1, 5), {}
    yield fixed_cycle, (521, 9), {}

    yield resize_after, (0, 0, 1), {}
    yield resize_after, (1, 0, 1), {}
    yield resize_after, (5, 5, -1), {}
    yield resize_after, (6, 5, -1), {}
    yield resize_after, (17, 5, -2), {}
    yield resize_after, (11, 7), {"change": 0}
    yield resize_after, (513, 5, 1), {}

    yield resize_before, (1, 0, 1, 1), {}
    yield resize_before, (5, 5, -1, 2), {}
    yield resize_before, (4, 5, -1, 2), {}
    yield resize_before, (13, -1, 2, 3), {}
    yield resize_before, (500, 7, 2), {"window": 5}

    yield switch_cycle, (8, 0, 0, 6), {}
    yield switch_cycle, (8, 6, 8, 0), {}
    yield switch_cycle, (8, 6, 4, -3), {}
    yield switch_cycle, (8, 6, 4, 2.5), {}
    yield switch_cycle, (8, 6, 4, None), {}
    yield switch_cycle, (631, 11, 630), {"replacement": 0}

    yield log_phases, (0, 0, 1, []), {}
    yield log_phases, (10, 6, -2, []), {}
    yield log_phases, (3, 6, -2), {"history": [9]}
    yield log_phases, (17, 7, 2, []), {}
