"""Price all carton sleeves using the last volume below the threshold.

After k shipments, twice the volume is k * (increase*k + 2*first - increase).
The generated contracts have positive first orders and increments, so this
volume increases strictly. Solving the quadratic at threshold minus one
keeps the entire shipment that reaches the threshold eligible for credit.
"""

from math import isqrt


def total(n, first, increase, threshold, price, credit):
    linear = 2 * first - increase
    volume = n * (linear + n * increase) // 2
    if volume < threshold:
        return volume * price

    # Flooring the square root before integer division preserves the
    # largest integer shipment count on the full-price side.
    root = isqrt(linear * linear + 8 * increase * (threshold - 1))
    count = (root - linear) // (2 * increase)
    regular_units = count * (linear + count * increase) // 2
    return (price + credit) * volume - credit * regular_units
