"""Sum directed LED tests using two endpoints of the stack.

For side s and step h, let p = s(s-h) and q = 2s-h. Increasing s by h
changes p to s(s+h) and q to 2s+h. Expanding the two differences gives

    delta(p*q)   = 6*h*s**2
    delta(p*p*q) = 10*h*s**4 + 2*h**3*s**2.

Thus the function below increases by 30*h*(s**4 - s**2), exactly 30*h
times the number of ordered pairs of distinct LEDs on this panel.
"""


def _boundary(s, h):
    p = s * (s - h)
    return p * (2 * s - h) * (3 * p - h * h - 5)


def total(bottom, top_side, step, rate, setup):
    panels = 1 - bottom
    if panels <= 0:
        return 0
    # Read from the top down. Adjacent boundary values cancel, leaving
    # just two evaluations for any stack size. The generated step is 1..3.
    end = top_side + panels * step
    difference = _boundary(end, step) - _boundary(top_side, step)
    tests = difference // (30 * step)
    return panels * setup + rate * tests
