"""One hour of wiring losses for a row of display lamps, in nanowatt-hours.

Ambient light falls along the display. The controller rounds the signed
offset from the reference down to whole lux. A reading just below the
reference therefore adds one milliamp to the lamp current. A positive
offset reduces current and saves energy in the lamp's dedicated cable.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # At lamp b the ambient light meets the reference. It drops by one
    # lux every d positions, with a fixed minimum spacing on short rows.
    b = rng.randint(35, 65) * n // 100
    drop = rng.randint(14, 38)
    d = max(2, (n + drop - 1) // drop)
    nominal = rng.randint(60, 100)  # milliamps at the reference
    first = rng.randint(20, 80)     # first cable's round trip in milliohms
    extra = rng.randint(1, 5)       # additional milliohms per position

    # Expand (first + extra*x) * (nominal - y)^2 in the requested order.
    square = nominal * nominal
    c = (first * square, extra * square, -2 * first * nominal, 0,
         -2 * extra * nominal, first, 0, 0, extra, 0)
    return n, -1, b, d, c


def direct(n, a, b, d, c):
    first, extra = c[5], c[8]
    nominal = -c[2] // (2 * first)
    total = 0
    for x in range(n):
        offset = (a * x + b) // d
        current = nominal - offset
        resistance = first + extra * x
        total += current * current * resistance  # mA squared times milliohms
    return total
