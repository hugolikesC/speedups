"""Evaluate a strip's sixth-power fatigue score at the two sweep boundaries."""


def _boundary(x, step):
    square = step * step
    pair = x * (x - step)
    return pair * (2 * x - step) * (3 * pair * (pair - square) + square * square)


def total(start, stop, step, cycles):
    """Sum an aligned sweep, with stop exactly one step past the last setting."""
    # Expanding the factored polynomial F above gives, for h = step,
    # F(x) = 6x^7 - 21h x^6 + 21h^2 x^5 - 7h^4 x^3 + h^6 x.
    # Thus F(x + h) - F(x) = 42h x^6, including for negative x.
    # The generated stop is start + n*h, so all interior terms cancel.
    # Only two evaluations are needed, with both endpoints below 10^14
    # in absolute value even at 10^13 settings.
    change = _boundary(stop, step) - _boundary(start, step)
    return (change // (42 * step)) * cycles
