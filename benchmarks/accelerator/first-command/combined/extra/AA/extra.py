"""Plan mug decoration time and the outbound weight of boxed pottery."""

from random import Random as _Random


def _decoration(seed, n):
    rng = _Random(seed)
    standard = rng.randint(35, 75)
    practice = rng.randint(3, 9)
    saving = rng.randint(2, 6)
    crest = rng.randint(18, 40)
    # Reserve a contiguous middle lot for a customer requesting a crest.
    first = n * rng.randint(15, 30) // 100
    stop = n - n * rng.randint(20, 35) // 100
    return standard, practice, saving, crest, first, stop


def curve(seed, n):
    """Total brush time in seconds for a run of n mugs."""
    standard, practice, saving, crest, first, stop = _decoration(seed, n)
    # The painter saves a few seconds with each repeat until up to speed.
    extra = ("*", saving, ("-", practice, "x"))
    training = ("if", "<", 0, 1, -practice, extra, 0)
    # Two linear tests keep the boundaries exact even on very long runs.
    logo = ("if", ">=", 0, 1, -first, ("if", "<", 0, 1, -stop, crest, 0), 0)
    return n, ("+", ("+", standard, training), logo)


def curve_direct(seed, n):
    """Time each mug in sequence, tracking the remaining practice delay."""
    standard, practice, saving, crest, first, stop = _decoration(seed, n)
    delay = practice * saving
    seconds = 0
    for mug in range(n):
        seconds += standard + delay
        if first <= mug < stop:
            seconds += crest
        if delay:
            delay -= saving
    return seconds


def _shipments(seed):
    rng = _Random(seed)
    capacity = rng.choice((6, 8, 12))
    initial = rng.randint(4, 24)
    growth = rng.randint(1, capacity - 1)
    mug = rng.randint(240, 470)
    carton = rng.randint(140, 310)
    return capacity, initial, growth, mug, carton


def rounded(seed, n):
    """Gross grams for n weekly deliveries under a growing wholesale order."""
    capacity, initial, growth, mug, carton = _shipments(seed)
    # Each dispatch needs a full carton and divider set even for a partial
    # final box. Adding capacity minus one rounds the carton count up.
    c = (mug * initial, mug * growth, carton, 0, 0, 0, 0, 0, 0, 0)
    return n, growth, initial + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Weigh the mugs and complete packaging for each dispatch."""
    capacity, quantity, growth, mug, carton = _shipments(seed)
    grams = 0
    for _ in range(n):
        boxes, remainder = divmod(quantity, capacity)
        if remainder:
            boxes += 1
        grams += mug * quantity + carton * boxes
        quantity += growth
    return grams
