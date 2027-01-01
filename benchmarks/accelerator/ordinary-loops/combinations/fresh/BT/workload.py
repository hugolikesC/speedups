"""Quote the cost of coating one face of a sequence of display panels.

Each successive panel is longer and wider, with a larger square corner
notch for cables. The shop increases its coating rate by a fixed amount
per panel. Dimensions are in millimetres and rates in cents per square
metre. The result is the unrounded order cost in millionths of a cent,
since one square metre contains a million square millimetres. An empty
order costs zero. Very long runs extrapolate the same pricing schedule.
"""
from random import Random


def generate(seed, n):
    rng = Random(seed)
    length = rng.randint(800, 1250)
    width = rng.randint(350, 650)
    notch = rng.randint(15, 45)
    rate = rng.randint(900, 2800)
    # The opening stays within one fifth of the shorter side.
    notch_step = rng.randint(1, 2)
    width_step = rng.randint(5 * notch_step, 12)
    length_step = rng.randint(width_step, 18)
    rate_step = rng.randint(1, 5)
    return (n, length, width, notch, rate,
            length_step, width_step, notch_step, rate_step)


def total(n, length, width, notch, rate,
          length_step, width_step, notch_step, rate_step):
    cost = 0
    for _ in range(n):
        area = length * width - notch * notch
        cost += area * rate
        length += length_step
        width += width_step
        notch += notch_step
        rate += rate_step
    return cost


def check(n, length, width, notch, rate,
          length_step, width_step, notch_step, rate_step):
    # Split the coated face into a full-width rectangle and a short strip
    # beside the notch. Derive each size directly from its panel number.
    costs = []
    for i in range(n):
        long_side = length + i * length_step
        short_side = width + i * width_step
        cut = notch + i * notch_step
        main = (long_side - cut) * short_side
        strip = cut * (short_side - cut)
        costs.append((main + strip) * (rate + i * rate_step))
    return sum(costs)
