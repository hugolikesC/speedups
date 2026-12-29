"""Chargeable shipping weight for print orders split among standard cartons."""

from bisect import bisect_left as _bisect_left


# Capacities in print kits, outside heights in cm, empty weights in grams.
_LIMITS = (25, 100, 250, 500)
_HEIGHTS = (3, 8, 17, 32)
_TARES = (80, 130, 220, 340)
_KIT_GRAMS = 15


def label():
    return "Shipping weight bands for boxed print kits"


def make(seed, n, k):
    if not n:
        return ()
    batch = seed * 10000
    offset = seed * 613
    return tuple(
        b"PACK %014d QTY=%05d" % (batch + i + 1, 1 + (offset + 137 * (i % k)) % 10000)
        for i in range(n)
    )


def prepare(item):
    return int(item[-5:])


def _carton_grams(box, units):
    gross = _TARES[box] + units * _KIT_GRAMS
    # Each 5 cubic cm counts as one gram under this shipping agreement.
    dimensional = (32 * 24 * _HEIGHTS[box] + 4) // 5
    return ((max(gross, dimensional) + 499) // 500) * 500


def finish(value):
    capacity = _LIMITS[-1]
    full, loose = divmod(value, capacity)
    grams = full * _carton_grams(-1, capacity) if full else 0
    if loose:
        grams += _carton_grams(_bisect_left(_LIMITS, loose), loose)
    return grams


def _fill_band(bands, units):
    box = _bisect_left(_LIMITS, units)
    tare = _TARES[box]
    # A half-kilogram band covers 2,500 cubic cm.
    size_band = (32 * 24 * _HEIGHTS[box] + 2499) // 2500
    mass_band = (tare + units * _KIT_GRAMS + 499) // 500
    charge = 500 * max(size_band, mass_band)

    # Every count in (low, high] selects this carton and has the same charge.
    low = _LIMITS[box - 1] if box else 0
    if mass_band > size_band:
        low = max(low, (charge - 500 - tare) // _KIT_GRAMS)
    high = min(_LIMITS[box], (charge - tare) // _KIT_GRAMS)
    bands[low + 1:high + 1] = [charge] * (high - low)
    return charge


def fast(items):
    if not items:
        return ()
    capacity = _LIMITS[-1]
    bands = [None] * (capacity + 1)
    bands[0] = 0
    full_charge = _fill_band(bands, capacity)
    quotes = {}
    results = []
    for item in items:
        digits = item[-5:]
        grams = quotes.get(digits)
        if grams is None:
            full, loose = divmod(int(digits), capacity)
            extra = bands[loose]
            if extra is None:
                extra = _fill_band(bands, loose)
            grams = full * full_charge + extra
            quotes[digits] = grams
        results.append(grams)
    return tuple(results)
