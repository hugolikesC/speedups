"""Plan late pickups and crate charges for a wholesale bakery."""

from random import Random as _Random


def _loading(seed):
    rng = _Random(2 * seed)
    # First order in trays, seconds per tray, common pickup deadline.
    return rng.randint(1, 5), 2 * rng.randint(3, 7), 60 * rng.randint(4, 15)


def curve(seed, n):
    """Count late tray-seconds when each successive order adds one tray.

    One bench packs orders in sequence. All trays in an order become
    ready together as soon as the packer finishes its last tray.
    """
    first, seconds, deadline = _loading(seed)
    # Through order x the bench handles (x+1)*(x+2*first)/2 trays.
    half = seconds // 2
    a = half
    b = half * (2 * first + 1)
    c = seconds * first - deadline
    late = ("+", ("*", ("+", ("*", a, "x"), b), "x"), c)
    tray_seconds = ("*", ("+", first, "x"), late)
    return n, ("if", ">", a, b, c, tray_seconds, 0)


def curve_direct(seed, n):
    """Advance the packing clock and charge only overdue orders."""
    first, seconds, deadline = _loading(seed)
    elapsed = total = 0
    for stop in range(n):
        trays = first + stop
        elapsed += trays * seconds
        if elapsed > deadline:
            total += trays * (elapsed - deadline)
    return total


def _freight(seed):
    rng = _Random(2 * seed + 1)
    # Pastries in the first order, growth per zone, slots per crate.
    first = rng.randint(12, 60)
    growth = rng.randint(1, 9)
    slots = rng.choice((12, 16, 24))
    # Cents per crate, per crate per zone, and per cardboard spacer.
    return first, growth, slots, rng.randint(40, 90), rng.randint(3, 12), rng.randint(1, 4)


def rounded(seed, n):
    """Budget freight in cents for one pastry shipment per delivery zone.

    Orders grow with distance. Each shop gets separate crates. Empty
    slots need spacers to keep the pastries from sliding in transit.
    """
    first, growth, slots, fee, rate, pad = _freight(seed)
    # Zone x+1 needs y whole crates and slots*y - first - growth*x spacers.
    c = (-pad * first, -pad * growth, fee + rate + slots * pad,
         0, rate, 0, 0, 0, 0, 0)
    return n, growth, first + slots - 1, slots, c


def rounded_direct(seed, n):
    """Fill each shop's crates and pad any partial crate."""
    count, growth, slots, fee, rate, pad = _freight(seed)
    total = 0
    for zone in range(1, n + 1):
        crates, loose = divmod(count, slots)
        if loose:
            crates += 1
            total += (slots - loose) * pad
        total += crates * (fee + zone * rate)
        count += growth
    return total
