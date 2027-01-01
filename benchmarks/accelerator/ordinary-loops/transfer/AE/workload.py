"""Compare surfacing quotes across a range of ramp sizes.

Each design scales the reference width and sloping length in metres by
k / (n + 1) for k from 1 to n. Rates are dollars per square metre. If the
surface cost exceeds the allowance, a supplier discounts the whole deck.
The allowance and total are in dollars multiplied by (n + 1) squared so
the estimator can average the quotes before rounding to cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    width = rng.randint(1, 2)
    length = rng.randint(3, 6)
    rate = rng.randint(18, 52)
    discount = rng.randint(2, 7)
    full_cost = width * length * rate
    allowance = rng.randint(full_cost // 6, full_cost // 2) * (n + 1) ** 2
    return n, width, length, rate, discount, allowance


def total(n, width, length, rate, discount, allowance):
    amount = 0
    for i in range(n):
        area = width * length * (i + 1) ** 2
        cost = area * rate
        if cost > allowance:
            amount += cost - area * discount
        else:
            amount += cost
    return amount


def check(n, width, length, rate, discount, allowance):
    # Find the last scale that pays the regular rate, including an exact tie.
    low, high = 0, n
    while low < high:
        middle = (low + high + 1) // 2
        if (width * middle) * (length * middle) * rate <= allowance:
            low = middle
        else:
            high = middle - 1

    # Charge the discounted rate everywhere and restore the difference
    # on the smaller decks using the sum of the first low squares.
    all_sizes = n * (n + 1) * (2 * n + 1) // 6
    regular_sizes = low * (low + 1) * (2 * low + 1) // 6
    return width * length * ((rate - discount) * all_sizes + discount * regular_sizes)
