"""Sum two-second runoff estimates by pairing readings about the midpoint.

Each interval contributes width times depth times the sum of the speeds.
For y = 2*t - (n - 1), twice each reading is its doubled midpoint value
plus its trend times y. Multiplying the three doubled readings gives eight
times the volume. Opposite y values cancel both odd powers, leaving only
the constant and quadratic terms. All calculations stay integral even
when the midpoint falls between readings.
"""


def total(n, width, depth, left, right, widening, rise, left_gain, right_gain):
    if n <= 0:
        return 0

    gain = left_gain + right_gain
    span = n - 1
    w = 2 * width + span * widening
    d = 2 * depth + span * rise
    speed = 2 * (left + right) + span * gain

    constant = w * d * speed
    quadratic = widening * rise * speed + (w * rise + d * widening) * gain
    # The n values of y from -span to span have sum of squares n*(n*n-1)/3.
    return n * (3 * constant + (n * n - 1) * quadratic) // 24
