"""Plan museum case graphics and humidity monitoring for a stepped gallery."""

from random import Random as _Random


def _print_order(seed):
    draw = _Random(seed).randint
    width, height = draw(45, 72), draw(38, 60)
    wider, taller = draw(1, 3), draw(1, 2)
    area_limit = 100 * draw(48, 72)
    standard = draw(2, 5)
    return width, height, wider, taller, area_limit, standard, standard + draw(1, 3)


def curve(seed, n):
    """Price successively larger case backdrops in mills at two rates per cm²."""
    w, h, dw, dh, limit, standard, oversize = _print_order(seed)
    width = ("+", w, ("*", dw, "x"))
    height = ("+", h, ("*", dh, "x"))
    rate = ("if", "<=", dw * dh, dw * h + dh * w, w * h - limit, standard, oversize)
    return n, ("*", ("*", width, height), rate)


def curve_direct(seed, n):
    """Apply the oversize rate to the whole print once its area exceeds the limit."""
    width, height, wider, taller, limit, standard, oversize = _print_order(seed)
    bill = 0
    for _ in range(n):
        area = width * height
        if area > limit:
            bill += oversize * area
        else:
            bill += standard * area
        width += wider
        height += taller
    return bill


def _wiring(seed):
    draw = _Random(seed + 1).randint
    first_cases, probes_per_case = draw(3, 8), draw(2, 4)
    ports = 4 * draw(2, 4)
    lead, first_run, pitch = 100 * draw(12, 27), 100 * draw(30, 100), 100 * draw(15, 35)
    return first_cases, probes_per_case, ports, lead, first_run, pitch


def rounded(seed, n):
    """Each row adds one case. Each hub needs a rack cable one row pitch longer."""
    cases, probes, ports, lead, run, pitch = _wiring(seed)
    initial = cases * probes
    costs = (initial * lead, probes * lead, run, 0, pitch, 0, 0, 0, 0, 0)
    return n, probes, initial + ports - 1, ports, costs


def rounded_direct(seed, n):
    """Count cable in mm for all probe leads and row hubs, including partial hubs."""
    cases, probes, ports, lead, run, pitch = _wiring(seed)
    length = 0
    for _ in range(n):
        sensors = cases * probes
        hubs, remaining = divmod(sensors, ports)
        if remaining:
            hubs += 1
        length += sensors * lead + hubs * run
        cases += 1
        run += pitch
    return length
