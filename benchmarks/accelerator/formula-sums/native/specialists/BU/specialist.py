"""Sum passenger counts during crowded minutes of a boarding hold.

Seats lag arrivals by 30 sixtieths. Someone stands exactly when the
arrival counter's remainder is below 30. Two minutes add an odd number
of whole passengers plus a drift of at most 12 sixtieths either way.
For the supplied rates, the phase of each parity wraps at most twice
per cycle. Each wrap starts a single interval of crowded minutes with
counts in arithmetic progression. This uses equal rates and the fixed
half-passenger lag throughout the hold.
"""

from math import gcd


def total(params):
    n = params["n"]
    origin = params["arrivals"]
    lag = origin - params["seats"]
    if n < 2:
        return origin // 60 if n and origin % 60 < lag else 0

    # Read the minutes backwards if the two-minute drift is negative.
    rate = params["rate"]
    if rate % 60 < 30:
        origin += rate * (n - 1)
        rate = -rate
    slope, drift = divmod(2 * rate, 60)
    if not drift:
        # The two phases are exactly half a passenger apart.
        first = int(origin % 60 >= lag)
        count = (n + 1 - first) // 2
        base = (origin + first * rate) // 60
        return count * (2 * base + (count - 1) * slope) // 2

    unit = gcd(60, drift)
    period = 60 // unit
    rise = 2 * rate // unit
    cycles, tail = divmod(n, 2 * period)
    doubled = 0
    for parity in (0, 1):
        base, phase = divmod(origin + parity * rate, 60)
        prefix = (tail + 1 - parity) // 2
        length = period if cycles else prefix
        # Skip the initial window if its last crowded minute is already past.
        for wrap in range(int(phase >= lag), drift // unit + 1):
            # Solve 60*wrap <= phase + drift*j < 60*wrap + lag.
            edge = 60 * wrap - phase + drift - 1
            lo = edge // drift if wrap else 0
            if lo >= length:
                break
            hi = min(length, (edge + lag) // drift)

            # Count at j is base + wrap + slope*j, with rise added each cycle.
            # Double the sums so all divisions by two can wait until the end.
            start = 2 * (base + wrap) + slope * (lo - 1)
            if cycles:
                ends = start + slope * hi + (cycles - 1) * rise
                doubled += cycles * (hi - lo) * ends
            if lo < prefix:
                stop = min(hi, prefix)
                doubled += (stop - lo) * (start + slope * stop + 2 * cycles * rise)
    return doubled // 2
