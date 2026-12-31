"""Sum a seasonal ride's wear reserve from its nested demand thresholds."""

from math import isqrt


def solve(n, expr):
    _, cycles, (_, unit_cost, allowance) = expr
    _, _, _, slope, peak_offset, peak, lower = cycles
    _, _, _, _, regular_offset, regular, quiet = lower
    _, _, _, _, load_offset, loaded, base = unit_cost
    _, _, _, _, credit_offset, adjustment, _ = allowance
    days = -credit_offset
    if n < 3:
        # The only possible days have zero demand.
        return quiet * (n * base + days * adjustment)

    # Demand is scale - (span - 2*x)**2. Each interval is [start, n-start).
    span = slope // 4
    scale = span * span
    regular_start = (n - isqrt(scale + regular_offset)) // 2
    load_start = (n - isqrt(scale - load_offset - 1)) // 2
    peak_start = (n - isqrt(scale + peak_offset - 1)) // 2

    # Start at the quiet rate and add the change at each nested boundary.
    regular_gain = regular - quiet
    peak_gain = peak - regular
    reserve = (n * quiet + (n - 2 * regular_start) * regular_gain) * base
    reserve += (n - 2 * load_start) * regular * (loaded - base)
    reserve += (n - 2 * peak_start) * peak_gain * loaded

    # The opening credit ends no later than the middle of the season.
    credited = days * quiet
    if days > regular_start:
        credited += (days - regular_start) * regular_gain
    if days > peak_start:
        credited += (days - peak_start) * peak_gain
    return reserve + adjustment * credited
