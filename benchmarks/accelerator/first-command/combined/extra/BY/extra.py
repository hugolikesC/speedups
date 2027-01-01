"""Plan heat pressing and carton supplies for a textile studio."""

from random import Random as _Random


def _press(seed):
    rng = _Random(2 * seed)
    steady = rng.randint(18, 36)
    warmup = rng.randint(4, 16)
    saving = rng.randint(1, 3)
    first = rng.randint(2, 12)
    last = first + rng.randint(3, 41)
    flip = rng.randint(3, 8)
    return steady, warmup, saving, first, last, flip


def curve(seed, n):
    """Estimate press seconds for n panels, including a reversible batch."""
    steady, warmup, saving, first, last, flip = _press(seed)
    # During warmup each new panel takes fewer seconds per press pass.
    cold = ("-", steady + saving * warmup, ("*", saving, "x"))
    dwell = ("if", "<", 0, 1, -warmup, cold, steady)
    # Both endpoints of the reversible batch require two passes and a flip.
    two_sided = ("+", ("*", 2, dwell), flip)
    return n, ("if", "<=", 1, -first - last, first * last, two_sided, dwell)


def curve_direct(seed, n):
    """Accumulate the press and handling time one panel at a time."""
    steady, warmup, saving, first, last, flip = _press(seed)
    seconds = 0
    for panel in range(n):
        dwell = steady + saving * max(0, warmup - panel)
        seconds += dwell
        if first <= panel <= last:
            seconds += flip + dwell
    return seconds


def _cartons(seed):
    rng = _Random(2 * seed + 1)
    first = rng.randint(1, 24)
    step = rng.randint(1, 5)
    capacity = rng.randint(8, 30)
    box = rng.randint(60, 180)
    pad = rng.randint(2, 8)
    return first, step, capacity, box, pad


def rounded(seed, n):
    """Total packing costs in cents for n orders of increasing swatch counts."""
    first, step, capacity, box, pad = _cartons(seed)
    # Round each order up to whole cartons. Every unused slot needs a pad
    # to keep the mounted fabric swatches upright in transit.
    c = (-first * pad, -step * pad, box + capacity * pad, 0, 0, 0, 0, 0, 0, 0)
    return n, step, first + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Charge full cartons and any partially filled last carton separately."""
    first, step, capacity, box, pad = _cartons(seed)
    cents = 0
    for order in range(n):
        full, loose = divmod(first + order * step, capacity)
        cents += full * box
        if loose:
            cents += box + (capacity - loose) * pad
    return cents
