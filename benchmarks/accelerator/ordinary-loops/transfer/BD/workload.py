"""Sum quotes for mixed orders of two editions of a shop catalog.

The pocket edition uses color and costs more to print. The full-size
monochrome edition weighs more. The shop wants the mean quote over mixes
that fit the original order's weight and printing budget. This is the sum
before dividing by the number of eligible mixes. Weights are in grams and
all money is in hundredths of a cent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    pocket_g = rng.randint(45, 75)
    full_g = rng.randint(130, 175)
    pocket_cost = 100 * rng.randint(135, 205)
    full_cost = 100 * rng.randint(65, 115)

    # Use a reference order to set both limits, including the exact fit.
    pocket_run = 1 + (n - 1) * rng.randint(50, 66) // 100
    full_run = 1 + (h - 1) * rng.randint(50, 66) // 100
    weight_limit = pocket_run * pocket_g + full_run * full_g
    print_limit = pocket_run * pocket_cost + full_run * full_cost

    setup = 10_000 * rng.randint(15, 40)
    margin = 100 * rng.randint(115, 155)
    rebate = rng.randint(1, 2)
    return (
        n + 1, h + 1, pocket_g, full_g, weight_limit,
        pocket_cost, full_cost, print_limit, setup, margin, rebate,
    )


def total(
    pocket_stop, full_stop, pocket_g, full_g, weight_limit,
    pocket_cost, full_cost, print_limit, setup, margin, rebate,
):
    quotes = 0
    for pocket in range(1, pocket_stop):
        for full in range(1, full_stop):
            if (pocket * pocket_g + full * full_g <= weight_limit
                    and pocket * pocket_cost + full * full_cost <= print_limit):
                # Each copy earns a rebate for every other copy in the order.
                quotes += (
                    setup + pocket * (pocket_cost + margin)
                    + full * (full_cost + margin)
                    - rebate * (pocket + full) * (pocket + full - 1)
                )
    return quotes


def check(
    pocket_stop, full_stop, pocket_g, full_g, weight_limit,
    pocket_cost, full_cost, print_limit, setup, margin, rebate,
):
    result = 0
    for full in range(1, full_stop):
        # Feasible pocket quantities for this full-size run start at one.
        count = min(
            pocket_stop - 1,
            (weight_limit - full * full_g) // pocket_g,
            (print_limit - full * full_cost) // pocket_cost,
        )
        if count > 0:
            copies = count * (count + 1) // 2
            result += count * (setup + full * (full_cost + margin))
            result += copies * (pocket_cost + margin)
            # Sum q*(q-1) from q=full+1 through full+count by telescoping.
            last = full + count
            result -= rebate * (last**3 - full**3 - count) // 3
    return result
