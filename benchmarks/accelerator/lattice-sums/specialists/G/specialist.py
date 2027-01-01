"""Count badge and sprite writes for the fixed-rate display workload."""

from math import gcd


def solve(n, left, rel, right, yes, no, total):
    """Bill every refresh for the badge and each new frame for one sprite.

    Initially 0 <= phase < period. Since 0 < step < period, the strict
    comparison detects exactly one arrival or none per refresh. Frame j
    arrives at tick j*period. The first refresh at or after that tick has
    age (phase - j*period) % step, including age zero on exact alignment.

    With g = gcd(step, period), the ages repeat after L = step/g arrivals.
    In any full cycle they permute phase % g + i*g for i in range(L).
    Sprite widths thus form an unordered arithmetic progression of stride
    2*g. Its variance is g*g*(L*L-1)/3 = (step*step-g*g)/3, giving the
    sum of squares from the mean. Only the shorter of the last partial
    cycle and its complement needs individual widths. Equivalently,
    L = fps / gcd(refresh, fps). Across the allowed rate pairs its
    maximum is 25, so at most 12 widths are evaluated for any n.
    """
    step, phase, period = right
    writes = n * no[0]
    frames = (phase + n * step) // period
    if not frames:
        return writes

    # The x coefficient of the square is 4*step*(side + 2*first_end).
    side = yes[1] // (4 * step) - 2 * left[1]
    if frames == 1:
        width = side + 2 * ((phase - period) % step)
        return writes + width * width

    g = gcd(step, period)
    length = step // g
    cycles, tail = divmod(frames, length)
    if tail:
        backward = tail + tail > length
        if backward:
            # Round up and subtract frames L, L-1, ... whose ages agree
            # with those for indices 0, -1, ... by periodicity.
            cycles += 1
            tail = length - tail
            tick = phase
            delta = period
        else:
            tick = phase - period
            delta = -period

        width = side + 2 * (tick % step)
        patch = width * width
        if tail > 1:
            for _ in range(tail - 1):
                tick += delta
                width = side + 2 * (tick % step)
                patch += width * width
        writes += -patch if backward else patch

    if cycles:
        mean = side + 2 * (phase % g) + step - g
        per_cycle = length * (3 * mean * mean + step * step - g * g) // 3
        writes += cycles * per_cycle
    return writes
