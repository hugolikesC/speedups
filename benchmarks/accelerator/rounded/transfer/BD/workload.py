"""Budget a phased rollout of racks holding two workstations per tray.

Each rack has twelve tray positions. As demand declines, the installer
rounds the planned load down to complete trays. The patch panel sits
above the last occupied tray. For each omitted tray, the installer charges
a slack adjustment on each remaining workstation lead. Prices are cents.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The fractional allowance delays the first tray removal. With x <= d
    # and 0 <= b < d, the signed row change y always lies in [-9, 0].
    d = max(12, n - 1)
    a = -rng.randint(3, 9)
    b = rng.randrange(d)

    # Convert the two per-workstation prices to rates for a complete tray.
    fitting = 2 * rng.randint(1200, 3100)
    adjustment = 2 * rng.randint(15, 85)
    # (12 + y) trays, each costing fitting - y * adjustment.
    c = (12 * fitting, 0, fitting - 12 * adjustment, 0, 0,
         -adjustment, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    fitting_per_station = c[0] // 24
    adjustment_per_lead = -c[5] // 2
    total = 0
    for x in range(n):
        trays = (12 * d + b + a * x) // d
        stations = 2 * trays
        omitted = 12 - trays
        total += stations * (fitting_per_station + omitted * adjustment_per_lead)
    return total
