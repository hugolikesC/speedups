"""Minute charges for railway traction power above a reserved allowance."""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    span = max(1, n - 1)
    gain = draw(5, 6)
    change = n * draw(40, 60) // 100
    base = draw(30, 55)
    discount = draw(3, 9)
    premium = draw(8, 17)

    # The contract includes one MW. The forecast peaks at 2.5 or 3 MW.
    limit = span * span
    second = ("if", ">", -gain, gain * span, -limit, 2, 1)
    blocks = ("if", ">", -2 * gain, 2 * gain * span, -limit, second, 0)
    adjustment = ("if", "<", 0, 1, -change, -discount, premium)
    return n, ("*", blocks, ("+", base, adjustment))


def direct(n, expr):
    _, blocks, price = expr
    _, _, a, b, c, second, _ = blocks
    span = b // -a
    # For integer u and positive k, k*u > limit iff u > floor(limit/k).
    first_limit = (-c) // (-a)
    second_limit = (-second[4]) // (-second[2])
    high_count, low_count = second[5], second[6]
    _, base, adjustment = price
    switch = -adjustment[4]
    early = base + adjustment[5]
    late = base + adjustment[6]

    total = 0
    for x in range(n):
        load = x * (span - x)
        if load > first_limit:
            count = high_count if load > second_limit else low_count
            total += count * (early if x < switch else late)
    return total
