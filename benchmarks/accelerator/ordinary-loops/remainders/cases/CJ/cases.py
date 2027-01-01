"""A filtered sum can still advance state on every rejected iteration."""


def fixed(n, step, offset, period, limit, price):
    """Control with a fixed unit price and a periodic selection."""
    total = 0
    for i in range(n):
        if (step * i + offset) % period < limit:
            total += price
    return total


def rising(n, step, offset, period, limit, price):
    """The first accepted step already includes its own price increase."""
    total = 0
    for i in range(n):
        price += 1
        if (step * i + offset) % period < limit:
            total += price
    return total


def drifting(n, step, offset, period, limit, price):
    """The offset used in the test includes all prior changes."""
    total = 0
    for i in range(n):
        offset += i - 1
        if (step * i + offset) % period < limit:
            total += price
    return total


def net(n, step, offset, period, limit, price):
    """The standing cost applies even when the filter never passes."""
    total = 0
    for i in range(n):
        total -= 1
        if (step * i + offset) % period < limit:
            total += price
    return total


def shrinking(n, step, offset, period, limit, price):
    """A positive initial divisor does not rule out a later exception."""
    total = 0
    for i in range(n):
        period -= 1
        if (step * i + offset) % period < limit:
            total += price
    return total


def metered(n, step, offset, period, limit, meter):
    """A shrinking period can reach zero after the visible meter update."""
    total = 0
    for i in range(n):
        meter[0] += 1
        period -= 1
        if (step * i + offset) % period < limit:
            total += meter[0]
    return total


def cases():
    """Exercise first hits, gaps, equality, empty scans and late errors."""
    for n, step, offset, period, limit, price in (
        (0, 1, 0, 0, 1, 5),
        (1, 1, 0, 1, 1, 3),
        (2, 2, 3, 5, 3, 4),
        (7, 1, -1, 8, 0, 2),
        (8, -3, 1, 8, 2, 7),
        (12, 0, 2, 6, 2, -1),
        (19, 3, -4, 7, 4, 0),
        (64, -2, -3, 5, 5, 9),
        (120, 5, 1, 9, 3, -2),
    ):
        for fn in (fixed, rising, drifting, net, shrinking):
            if n in (7, 19):
                yield fn, (n, step, offset, period, limit), {"price": price}
            else:
                yield fn, (n, step, offset, period, limit, price), {}
        yield metered, (n, step, offset, period, limit, [price]), {}
