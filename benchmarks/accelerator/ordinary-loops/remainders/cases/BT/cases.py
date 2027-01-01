"""An assignment can replace a loop bound or change a divisor to zero.

Parameter updates can carry over to the next iteration. A write to the
loop index disappears when the loop binds the next value.
"""


def fixed(n, offset, period):
    # Control with a fixed offset and a distinct index.
    return sum((i + offset) % period for i in range(n))


def shadow(i, offset, period):
    # The argument sets the bound before the generator binds i.
    return sum((i + offset) % period for i in range(i))


def replace(n, offset, period):
    # This alias never uses the incoming offset or its previous value.
    total = 0
    for i in range(n):
        offset = (2 * i + 1) % period
        total += offset * (i + 1)
    return total


def drift(n, offset, period):
    # The right side sees the previous offset, including earlier additions.
    total = 0
    for i in range(n):
        offset = offset + i
        total += offset % period
    return total


def reflect(n, offset, period):
    # Both the test and the charge must see the reassigned index.
    total = 0
    for i in range(n):
        i = offset - i
        if i % period >= 2:
            total += i
    return total


def countdown(n, offset, period):
    # The trip count stays fixed while the charge uses the remaining count.
    total = 0
    for i in range(n):
        n = n - 1
        total += n * ((i + offset) % period)
    return total


def shrinking(n, period):
    # The first divisor is already one less than the argument.
    total = 0
    for i in range(n):
        period = period - 1
        total += (i + 5) % period
    return total


def reset(total, period):
    # Initialization replaces the bound before the loop can read it.
    total = 0
    for i in range(total):
        total += (i + 1) % period
    return total


def cases():
    """Contrast discarded arguments, carried values and per-iteration writes."""
    for n, offset, period in ((0, 4, 0), (1, -3, 5), (2, 4, 3), (3, 4, 3),
                              (8, 2, 4), (23, -7, 6), (64, 0, 1), (120, 12, 11)):
        yield fixed, (n, offset, period), {}
        yield shadow, (), {"i": n, "offset": offset, "period": period}
        yield replace, (n, offset, period), {}
        yield drift, (n, offset), {"period": period}
        yield reflect, (n,), {"offset": offset, "period": period}
        yield countdown, (n, offset, period), {}
    yield replace, (8, -9, 4), {}
    for n, period in ((0, 1), (1, 1), (3, 4), (4, 4), (7, 0), (9, -3)):
        yield shrinking, (n,), {"period": period}
    yield reset, (12, 0), {}
    yield reset, (), {"total": 13, "period": 5}
    for fn in (shadow, drift, reflect, countdown):
        yield fn, (513, -5, 9), {}
