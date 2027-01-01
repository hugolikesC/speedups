"""Recurring visits on a calendar with Monday numbered zero.

A weekly step can freeze the weekday. On longer rosters a visit may
reach only a subset of positions, even across many complete weeks.
"""


def weekends(n, first, gap):
    """Saturday is included at the lower boundary."""
    return sum(1 for i in range(n) if (gap * i + first) % 7 >= 5)


def duty_fees(n, first, gap, period, premium):
    """The premium applies on one specific day of a repeating roster."""
    total = 0
    for i in range(n):
        if (gap * i + first) % period == premium:
            total += 10 + 2 * i
        else:
            total += 4
    return total


def parcel_days(n, until_pickup, gap, period=14):
    """Batch i has i+1 parcels. A departure on pickup day has zero wait."""
    return sum((i + 1) * ((until_pickup - gap * i) % period) for i in range(n))


def staffed_visits(n, first, stride, closing=10):
    """A week has fourteen half-days. Even strides skip alternate slots."""
    return sum(1 for i in range(n) if (stride * i + first) % 14 < closing)


def weekend_sessions(n, first, stride):
    """Convert half-days to whole days before testing the weekday."""
    return sum(1 for i in range(n) if ((stride * i + first) // 2) % 7 >= 5)


def record_mondays(n, first, gap, days):
    """A first visit may change the log even when the sum stays zero."""
    total = 0
    for i in range(n):
        if (gap * i + first) % 7 == 0:
            days.append(first + gap * i)
            total += i
    return total


def cases():
    yield weekends, (0, 6, 7), {}
    yield weekends, (1, 5, 14), {}
    yield weekends, (19, 4, 7), {}
    yield weekends, (19, -1, -7), {}
    yield weekends, (8, 6, 0), {}
    yield weekends, (452, 5, 14), {}

    # The same Friday in successive weeks may have different duty rates.
    for premium in (4, 5, 11, 12, 14, -1):
        yield duty_fees, (17, 4, 7, 14), {"premium": premium}
    yield duty_fees, (503, -3, 6, 21, 0), {}
    yield duty_fees, (12, 1, -4, -14, -3), {}
    yield duty_fees, (0, 4, 7, 0, 4), {}
    yield duty_fees, (1, 4, 7, 0, 4), {}

    for n in (6, 7, 8, 601):
        yield parcel_days, (n, 1, 4), {}
    yield parcel_days, (15, 0, 7), {"period": 28}
    yield parcel_days, (29, -1, -6, 21), {}
    yield parcel_days, (3, 0, 7, 0), {}

    for closing in (0, 9, 10, 11, 14):
        yield staffed_visits, (15, 1, 6), {"closing": closing}
    yield staffed_visits, (687, -2, -4), {}
    yield weekend_sessions, (21, -1, 7), {}
    yield weekend_sessions, (22, 10, -3), {}
    yield record_mondays, (1, 0, 7, []), {}
    yield record_mondays, (8, -7, 7), {"days": [-14]}
    yield record_mondays, (8, 1, 7, []), {}
