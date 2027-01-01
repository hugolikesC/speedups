"""Sum cubed clock errors by subtracting two endpoint values.

For error step d, let F(x) = (x * (x - d)) ** 2. Then
F(x + d) - F(x) = x**2 * ((x + d)**2 - (x - d)**2) = 4*d*x**3.
Summing cancels every interior F, even for a negative step. The number
of arithmetic operations is fixed for all lengths through 10**13.
"""


def total(newest, stop, stride, drift_ppm, offset_ps):
    # Round the signed distance divided by stride up to a whole sample count.
    n = max(0, -((newest - stop) // stride))
    first = offset_ps + newest * drift_ppm
    step = stride * drift_ppm
    if step == 0:
        return n * first**3

    after = first + n * step
    return ((after * (after - step))**2 - (first * (first - step))**2) // (4 * step)
