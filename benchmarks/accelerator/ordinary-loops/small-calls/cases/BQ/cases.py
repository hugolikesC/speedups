"""Parcel counts and charges in cents for a counter with repeating demand.

An omitted shift count can hide a long schedule. A large price can apply
to one parcel or none. A change at shift 384 first affects a 385-shift
schedule because shifts are numbered from zero.
"""


def packed(requests, first, second, start, n=385):
    pivot = n // 2
    count = 0
    for shift in range(n):
        capacity = first if shift < pivot else second
        index = (start + shift) % 4
        count += min(requests[index], capacity)
    return count


def invoice(requests, first, second, price, /, *, n=384):
    period = len(requests)
    pivot = n // 2
    items = 0
    for shift in range(n):
        capacity = first if shift < pivot else second
        items += min(requests[shift % period], capacity)
    return items * price


def changeover(requests, first, second, switch, old_price, new_price, n=960):
    cents = 0
    for shift in range(n):
        demand = requests[shift % len(requests)]
        if shift < switch:
            cents += min(demand, first) * old_price
        else:
            cents += min(demand, second) * new_price
    return cents


def overflow(requests=(1, 6, 3, 8), first=3, second=7, price=2, n=975):
    """Pay a backup carrier for each parcel beyond the local capacity."""
    pivot = n // 3
    return sum(
        max(0, requests[i % 4] - (first if i < pivot else second)) * price
        for i in range(n)
    )


def cases():
    high = 10**12
    return [
        (packed, ([1, 6, 3, 8], 3, 7, 1, 383), {}),
        (packed, ([1, 6, 3, 8], 3, 7, 1), {"n": 384}),
        (packed, ([1, 6, 3, 8], 3, 7, 1), {}),
        (packed, ([9, 4, 0, 2], None, 2, 0), {"n": 1}),
        (packed, ([9, 4, 0, 2], None, 2, 0), {"n": 2}),

        (invoice, ([1, 4], high, 2, high), {"n": 1}),
        (invoice, ([1, 4], 2, 3, high), {}),
        (invoice, ([1, 4], 2, 3, 1), {"n": 385}),
        (invoice, ([], high, high, high), {"n": 0}),
        (invoice, ([1, 4], 2, 3), {"price": 5, "n": 7}),
        (invoice, ([1, 4], 2, 3, 5), {"n": 384.0}),

        (changeover, ([5, 0, 3], 2, 4, 7, 3, 1), {}),
        (changeover, ([5, 0, 3], None, 4, 0, high, 1), {"n": 3}),
        (changeover, ([5, 0, 3], 2, 4, 384, 3, None), {"n": 384}),
        (changeover, ([5, 0, 3], 2, 4, 384, 3, None), {"n": 385}),
        (changeover, ([5, 0, 3], 2, 4, 384, 3, high), {"n": 384}),
        (changeover, ([5, 0, 3], 2, 4, 384, 3, high), {"n": 385}),

        (overflow, (), {}),
        (overflow, (), {"n": True, "second": 0, "price": high}),
        (overflow, (), {"n": -high, "requests": ()}),
    ]
