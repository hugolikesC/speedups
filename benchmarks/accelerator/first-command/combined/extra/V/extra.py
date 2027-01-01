"""Plan warehouse retrieval trips and pallet space between outbound pickups."""

import random as _random


def _travel(seed):
    rng = _random.Random(2 * seed)
    # Round-trip seconds per bay, cart startup and tote handling.
    ride = rng.randint(2, 3)
    walk = ride + rng.randint(2, 5)
    return walk, ride, rng.randint(12, 36), rng.randint(5, 20)


def curve(seed, n):
    """Retrieve one tote per bay from the aisle entrance by the faster method."""
    walk, ride, startup, handle = _travel(seed)
    bays = ("+", "x", 1)
    on_foot = ("*", walk, bays)
    by_cart = ("+", startup, ("*", ride, bays))
    # Walking saves the startup time but costs extra seconds per bay.
    extra = walk - ride
    trip = ("if", "<=", 0, extra, extra - startup, on_foot, by_cart)
    return n, ("+", handle, trip)


def curve_direct(seed, n):
    """Count seconds for separate round trips to bays one through n."""
    walk, ride, startup, handle = _travel(seed)
    seconds = 0
    for bay in range(1, n + 1):
        foot_time = bay * walk
        cart_time = startup + bay * ride
        if foot_time <= cart_time:
            seconds += foot_time
        else:
            seconds += cart_time
        seconds += handle
    return seconds


def _staging(seed):
    rng = _random.Random(2 * seed + 1)
    capacity = rng.choice((12, 16, 24, 36, 48))
    initial = rng.randrange(capacity)
    incoming = rng.randrange(4) * capacity + rng.randrange(1, capacity)
    return initial, incoming, capacity, rng.choice((5, 10, 15, 20))


def rounded(seed, n):
    """Total pallet-minutes when cartons arrive at the start of each interval."""
    initial, incoming, capacity, minutes = _staging(seed)
    # A partly filled pallet still occupies one space until the final pickup.
    offset = initial + incoming + capacity - 1
    return n, incoming, offset, capacity, (0, 0, minutes, 0, 0, 0, 0, 0, 0, 0)


def rounded_direct(seed, n):
    """Fill the open pallet first and count every occupied space each interval."""
    loose, incoming, capacity, minutes = _staging(seed)
    full = 0
    total = 0
    for _ in range(n):
        filled, loose = divmod(loose + incoming, capacity)
        full += filled
        total += full * minutes
        if loose:
            total += minutes
    return total
