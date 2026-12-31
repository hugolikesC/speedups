"""Sum squared buzzer arrival differences for the three-seat model."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 3:
        return 0

    _, left, right = expr[1]
    bias = left[1] - right[1]
    p = left[2][1]
    q = right[2][1]
    delta = p - q

    # Twenty times the mean square, from the two positive seat gaps.
    slope = 2 * (delta * delta + p * q)
    mean20 = 20 * bias * bias + (n + 1) * (
        5 * delta * (2 * bias + delta) + (n - 3) * slope
    )
    # Multiply by the number of triples before dividing to keep exactness.
    return n * (n - 1) * (n - 2) * mean20 // 120
