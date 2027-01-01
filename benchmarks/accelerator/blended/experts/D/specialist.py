"""Cooling score by summing changes in squared depth below the target.

The level z = -y increases by zero or one at each sample. The drop step
is 1, 2 or 3, so the inverse crossing times have a short remainder cycle.
There is no iteration over samples or levels.
"""

from math import isqrt


def solve(n, a, b, d, expr, total):
    step = -a
    last = step * (n - 1) - b
    if last <= d:  # Even the lowest noise power excludes depths 0 and 1.
        return 0

    modes = expr[6]
    change, wide, fine = -modes[5], -modes[6][5], modes[7]
    high = (last + d - 1) // d
    if fine[2] == "<":
        # At change, step*change/d <= 40 and b/d >= 8. Thus the
        # clip limit (at least 34) cannot affect earlier wide samples.
        if high > fine[5]:
            high = fine[5]
        fine = fine[7]
    power = -fine[5]

    # The lower noise power after the switch makes the scoring samples
    # a single suffix. At the switch, scoring either already started,
    # starts immediately, or must wait for the fine threshold.
    level = isqrt(wide)
    onset = (b + level*d) // step + 1
    if onset <= change:
        if onset >= n:
            return 0
        noise = (min(change, n) - onset) * (wide - power)
    else:
        level = isqrt(power)
        onset = (b + level*d) // step + 1
        if onset < change:
            onset = change
            level = (step*change - b + d - 1) // d
        if onset >= n:
            return 0
        noise = 0
    noise += (n - onset) * power

    # The first sample above j is T(j) = 1 + floor((b + d*j)/step).
    # Start with level squared, then add (2*j+1)*(n-T(j)) for every
    # j from level through high-1. A jump at onset counts in full.
    lo2 = level * level
    hi2 = high * high
    weight = hi2 - lo2
    moment = (high*(high-1)*(4*high+1) - level*(level-1)*(4*level+1)) // 6
    score = (n-1)*hi2 - (onset-1)*lo2 - noise

    # Subtract the weighted floor sum. If d is a multiple of step
    # the crossing times are affine. Otherwise d is its own inverse
    # modulo step. Sum weights by nonzero remainder class.
    delta = d % step
    if not delta:
        return score - (b // step)*weight - (d // step)*moment

    j = level + ((1-b)*delta - level) % step
    count = (high - j + step - 1) // step
    correction = count * (2*j + 1 + step*(count-1))
    if step == 3:
        j = level + (j + delta - level) % 3
        count = (high - j + 2) // 3
        correction += 2 * count * (2*j + 3*count - 2)
    return score - (b*weight + d*moment - correction) // step
