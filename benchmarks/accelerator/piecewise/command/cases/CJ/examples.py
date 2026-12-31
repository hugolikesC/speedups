"""Exact scanner dwell time and energy consumed during a pulse test."""


def cases():
    # Film inspection in microseconds, one sample per millimetre of a 200 m roll.
    # A 20 mm splice needs longer exposures and a pause at its far edge.
    h = 100_000
    offset = ("-", "x", h)
    dwell = ("if", "<=", 1, -2*h, h*h - 100, ("+", 8, ("*", offset, offset)), 3)
    # Four passes within one micrometre. The centre score is exactly -1.
    passes = ("if", "<", 10**6, -2*h*10**6, h*h*10**6 - 1, 4, 1)
    pause = ("if", "==", -1, 2*(h + 10), -(h + 10)**2, 1250, 0)
    scan = ("+", ("*", passes, dwell), pause)

    # Milliwatts sampled each nanosecond sum to picojoules over a million seconds.
    # The final ten samples include a quartic decay and one blanked clock.
    end = 10**15
    blank = end - 2
    remaining = ("-", ("*", 1000, ("*", 10**6, 10**6)), "x")
    square = ("*", remaining, remaining)
    pulse = ("if", "<=", 1, -2*end, end*end - 100, ("*", square, square), 0)
    power = ("if", "!=", 1, -2*blank, blank*blank, ("+", 12, pulse), 0)

    return (("splice", 200_000, scan), ("pulse", end, power))
