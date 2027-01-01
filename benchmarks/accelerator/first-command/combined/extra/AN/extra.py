"""Crew pay and prop return time across alternative theatre rehearsal plans."""

from random import Random as _Random


def _call(seed):
    rng = _Random(2 * seed)
    crew = rng.randint(2, 5)
    rate = 2 * rng.randint(18, 30)  # cents per person per minute
    setup = rng.randint(12, 18)
    change = rng.randint(2, 5)
    minimum = rng.choice((30, 40, 45))
    limit = rng.choice((120, 150, 180))
    return crew, rate, setup, change, minimum, limit


def curve(seed, n):
    """Total quotes in cents for calls rehearsing one through n prop changes."""
    crew, rate, setup, change, minimum, limit = _call(seed)
    first = setup + change
    minutes = ("+", first, ("*", change, "x"))
    paid = ("if", "<", 0, change, first - minimum, minimum, minutes)
    # Add the extra half rate only for actual minutes past the limit.
    overtime = ("if", ">", 0, change, first - limit, ("-", minutes, limit), 0)
    wages = ("+", ("*", rate, paid), ("*", rate // 2, overtime))
    return n, ("*", crew, wages)


def curve_direct(seed, n):
    """Price ordinary minutes and overtime separately for each booking."""
    crew, rate, setup, change, minimum, limit = _call(seed)
    total = 0
    for changes in range(1, n + 1):
        elapsed = setup + changes * change
        ordinary = max(minimum, min(elapsed, limit))
        pay = ordinary * rate
        if elapsed > limit:
            pay += (elapsed - limit) * (3 * rate // 2)
        total += crew * pay
    return total


def _strike(seed):
    rng = _Random(2 * seed + 1)
    opening = rng.randint(2, 10)
    per_scene = rng.randint(3, 6)
    capacity = rng.randint(8, 14)
    packing = rng.randint(4, 11)  # seconds per fragile prop
    nearest = rng.randint(7, 20)  # seconds from stage to the first cart bay
    spacing = rng.randint(2, 5)   # extra seconds to each successive bay
    return opening, per_scene, capacity, packing, nearest, spacing


def rounded(seed, n):
    """Seconds to pack and return props for zero through n-1 extra scenes."""
    opening, per_scene, capacity, packing, nearest, spacing = _strike(seed)
    # Even a partial cart needs a trip. With y carts the crew walks to
    # bays 0 through y-1 and back, taking 2*nearest*y + spacing*y*(y-1).
    c = (packing * opening, packing * per_scene, 2 * nearest - spacing,
         0, 0, spacing, 0, 0, 0, 0)
    return n, per_scene, opening + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Count full and partial carts and pair the nearest and farthest trips."""
    opening, per_scene, capacity, packing, nearest, spacing = _strike(seed)
    total = 0
    for scenes in range(n):
        props = opening + scenes * per_scene
        carts, remainder = divmod(props, capacity)
        if remainder:
            carts += 1
        farthest = nearest + (carts - 1) * spacing
        total += props * packing + carts * (nearest + farthest)
    return total
