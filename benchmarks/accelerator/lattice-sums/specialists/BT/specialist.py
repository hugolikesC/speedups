"""Sum squared streak rounding errors by complete subpoint cycles.

The shifted counter z exceeds the base y by zero or one. Adding the
displayed bonus to y therefore pays z+1 whole points. With an even unit
u, half h and shifted numerator t, the error in subpoints is h - (t % u).
The step is coprime to u. Each cycle visits all residues and contributes
h² + 2*(1² + ... + (h-1)²) = u*(u²+2)/12.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    step, phase, unit = right
    half = unit // 2
    if n <= 2:
        first = phase % unit - half
        if n == 1:
            return first * first
        second = first + step
        if second >= half:
            second -= unit
        return first*first + second*second

    cycles, count = divmod(n, unit)
    if not count:
        return cycles * (unit * (unit*unit + 2) // 12)

    subtract = count > half
    if subtract:
        # Subtract the missing suffix of one more cycle. Its reversed
        # phases start at phase-step and decrease by step. Negating the
        # residues preserves squared errors and restores a positive step.
        cycles += 1
        count = unit - count
        phase = step - phase

    start = phase % unit
    error = start - half
    if count >= 8 and (end := start + (count-1)*step) < 2*unit:
        # Sum the squares of an arithmetic progression. If a term t
        # wraps, its square changes by -2*unit*(t-unit). Wrapped terms
        # form one final arithmetic progression, including any exact tie.
        twice_mean = start + end - unit
        tail = count * (3*twice_mean*twice_mean + (count*count-1)*step*step) // 12
        if end >= unit:
            over = end - unit
            wrapped = over // step + 1
            tail -= unit * wrapped * (2*over - (wrapped-1)*step)
    else:
        # The largest scoring unit is 100. At most 49 updates remain.
        tail = error * error
        for _ in range(1, count):
            error += step
            if error >= half:
                error -= unit
            tail += error * error

    if not cycles:
        return tail
    full = cycles * (unit * (unit*unit + 2) // 12)
    return full - tail if subtract else full + tail
