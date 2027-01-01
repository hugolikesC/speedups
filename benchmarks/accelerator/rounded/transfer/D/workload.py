"""Material quote for foam tape wound onto reels of different widths.

The estimator totals the quotes before averaging over possible slit widths.
Each width step is 0.01 mm. Wider grades get a longer winding cycle, but a
reel is sold in whole turns, so unused encoder ticks buy no extra tape.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = rng.choice((32768, 65536, 131072))  # encoder ticks per turn
    b = rng.randint(7 * d, 25 * d)
    a = rng.randrange(13, 73, 2)  # extra ticks per width step
    width = rng.randint(500, 1200)
    rate = rng.randint(1, 3)  # microcents per 0.01 square millimetre

    # The first wrap consumes core mm. Each new layer adds 2*gain mm
    # to the wrap length, so y full turns use y*(core + gain*(y-1)) mm.
    core = rng.randint(154, 245)
    gain = rng.randint(1, 3)
    linear = rate * (core - gain)
    quadratic = rate * gain
    c = (0, 0, width * linear, 0, linear, width * quadratic,
         0, 0, quadratic, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    initial_width = c[2] // c[4]
    first_price = c[4] + c[8]  # per width unit
    price_step = 2 * c[8]
    total = 0
    for x in range(n):
        turns = (b + a * x) // d
        last_price = first_price + (turns - 1) * price_step
        # Pair the outer turns with the inner turns to price this reel.
        total += (initial_width + x) * turns * (first_price + last_price) // 2
    return total
