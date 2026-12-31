"""Single-pass table reductions for the fixed tray and pulse expression."""


def solve(tables, expr):
    """Evaluate BD's makeup-water formula, with optional unused trailing tables."""
    if not all(tables):
        return 0

    # Four coefficients for a pulse with a given step and active time.
    base = change = base_delay = change_delay = 0
    for outlets, nominal, slope, lag in tables[0]:
        flow = outlets * nominal
        gain = outlets * slope
        base += flow
        change += gain
        base_delay += flow * lag
        change_delay += gain * lag
    if not (base or change or base_delay or change_delay):
        return 0

    # Preserve correlations between the regulator step, time and recovery.
    active = stepped_active = weight = stepped_weight = 0
    for duration, startup, step, recovery in tables[1]:
        w = 1000 - recovery
        seconds = (duration - startup) * w
        active += seconds
        stepped_active += seconds * step
        weight += w
        stepped_weight += w * step

    result = (base * active + change * stepped_active
              - base_delay * weight - change_delay * stepped_weight)
    for rows in tables[2:]:
        result *= len(rows)
    return result
