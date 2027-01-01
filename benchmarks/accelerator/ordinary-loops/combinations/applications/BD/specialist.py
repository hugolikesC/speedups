"""Count paired camera seconds by relative phase and complete laps."""

from math import gcd


def _ramp(height, step, count):
    """Sum the positive terms of height - j*step over count slow holds."""
    if height <= 0:
        return 0
    length = (height + step - 1) // step
    if length > count:
        length = count
    return length * (2 * height - (length - 1) * step) // 2


def total(n, visible_dwell, thermal_dwell, sectors):
    a, b = visible_dwell, thermal_dwell
    if a > b:
        a, b = b, a
    if n <= a or a == b:
        return n

    turn = a * sectors
    drift = b - a
    stride = gcd(turn, drift)
    holds, tail = divmod(n, b)
    cycles, holds = divmod(holds, turn // stride)

    # Each slow hold advances relative phase by drift modulo turn.
    # A whole cycle visits every multiple of stride exactly once. Hence
    # every pair of local seconds in [0,a) and [0,b) with equal residues
    # modulo stride matches once. Both ranges have the same remainder.
    r = a % stride
    paired = cycles * ((a * b + r * (stride - r)) // stride)

    # A fast hold k laps ahead starts at u = k*turn - j*drift relative
    # to slow hold j. With R(x) = max(x, 0), the length of the intersection
    # of [u,u+a) with [0,b) is R(u+a) - R(u) - R(u-drift) + R(u-b).
    # Sum each ramp over j. At most drift // stride + 1 laps contribute.
    if holds:
        for lag in range(0, holds * drift + a, turn):
            paired += (_ramp(lag + a, drift, holds)
                       - _ramp(lag, drift, holds)
                       - _ramp(lag - drift, drift, holds)
                       + _ramp(lag - b, drift, holds))

    # A partial slow hold can cross a complete fast turn.
    if tail:
        phase = holds * drift % turn
        turns, end = divmod(phase + tail, turn)
        paired += turns * a + min(a, end) - min(a, phase)
    return paired
