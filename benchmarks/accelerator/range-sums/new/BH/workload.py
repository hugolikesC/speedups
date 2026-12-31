"""Registration spread between pairs of folded book signatures."""


def generate(seed, n):
    """Choose integer shifts in micrometres for a bindery calibration run."""
    settings, bend = divmod(seed, 4)
    settings, cross = divmod(settings, 9)
    _, feed = divmod(settings, 6)
    along = 3 + feed
    initial = 4 - cross
    curve = (1, -1, 2, -2)[bend]

    later = ("var", 0)
    earlier = ("var", 1)

    def sideways(i):
        # The first sideways shift is initial. Each next shift adds 2*curve.
        return ("*", i, ("+", initial, ("*", curve, ("-", i, 1))))

    dx = ("*", along, ("-", later, earlier))
    dy = ("-", sideways(later), sideways(earlier))
    cost = ("+", ("*", dx, dx), ("*", dy, dy))
    return ((n,), (0, 1)), cost


def direct(bounds, expr):
    """Measure each pair once while moving the earlier endpoint forward."""
    along = expr[1][1][1]
    drift = expr[2][1][1][2]
    initial, curve = drift[1], drift[2][1]
    increment = 2 * curve
    total = 0
    for later in range(bounds[0][0]):
        dx = along * later
        dy = later * (initial + curve * (later - 1))
        shift = initial
        for earlier in range(later):
            total += dx * dx + dy * dy
            dx -= along
            dy -= shift
            shift += increment
    return total
