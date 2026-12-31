"""Closed form for equal counts of cadence samples and front chainrings."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0

    _, wheel_mm, cadence = expr[1]
    tooth_step = expr[2][1]
    first_rpm, rpm_step = cadence[1], cadence[2][1]
    endpoint_sum = 2 * first_rpm + (n - 1) * rpm_step

    # Cadence sum is n * endpoint_sum / 2. Ring gaps sum to n(n² - 1) / 6.
    square = n * n
    return (wheel_mm * tooth_step * endpoint_sum) * (square * (square - 1)) // 12
