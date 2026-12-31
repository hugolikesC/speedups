"""Exact focus penalties and detector test counts."""


def cases():
    # A line scanner penalizes the fourth power of quadratic focus error.
    # Give the center strip fivefold weight and ignore two dead pixels.
    offset = ("-", "x", 100000)
    error = ("-", ("*", offset, offset), ("*", 20000, 20000))
    square = ("*", error, error)
    strip = ("if", "<=", 1, -200000, 60000 * 140000, 5, 1)
    a, b = 17321, 121983
    weight = ("if", "==", 1, -a - b, a * b, 0, strip)
    focus = ("*", ("*", square, square), weight)

    # Count test patterns for a one-second detector run in femtoseconds.
    # Four named inputs fire at distinct ticks before the trigger and
    # four others at distinct ticks after it, in any order on each side.
    def assignments(ticks):
        return ("*", ("*", ticks, ("-", ticks, 1)),
                ("*", ("-", ticks, 2), ("-", ticks, 3)))

    n = 10**15
    span = ("*", 100000, ("*", 100000, 100000))
    later = ("-", ("-", span, 1), "x")
    # The last nanosecond tests three trigger modes except for a
    # three-tick blanking interval centered on a synchronization pulse.
    sync = n - 500000
    burst = ("if", "<=", 1, -2 * sync, sync * sync - 1, 0, 3)
    modes = ("if", "<", 0, 1, -(n - 1000000), 1, burst)
    patterns = ("*", assignments("x"), ("*", modes, assignments(later)))
    return (("focus", 200000, focus), ("triggers", n, patterns))
