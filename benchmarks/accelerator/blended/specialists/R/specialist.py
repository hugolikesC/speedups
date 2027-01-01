"""Touring lighting hire by crew shifts and individual pack thresholds.

The available bar wattages and pack capacities make d/a an integer or
an integer plus or minus 1/2, 1/3 or 1/9. This lets us sum pack counts
in constant work without the general rounded-sum callback.
"""


def _missing(m, first, stride, sign, period, phase):
    """Count nights before packs 2 through m+1 first become necessary."""
    missed = m * (2 * first + (m - 1) * stride) // 2
    if sign:
        # Sum floor((i+phase)/period) for 0 <= i < m. The omitted
        # prefix of length phase contributes zero since phase < period.
        length = m + phase
        groups = length // period
        missed += sign * (groups * (2 * length - (groups + 1) * period) // 2)
    return missed


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, setup, (_, bar_price, _)), (_, rate, _) = expr
    base, larger = setup[6], setup[7]
    rig = n * base + bar_price * n * (n - 1) // 2
    # Each setup increase applies strictly after its inclusive bar limit.
    nights = n + setup[5] - 1
    if nights > 0:
        if type(larger) is tuple:
            late = n + larger[5] - 1
            if late > 0:
                rig += late * (larger[7] - larger[6])
            larger = larger[6]
        rig += nights * (larger - base)

    limit, regular, reduced = -rate[5], rate[6], rate[7]
    peak = (a * (n - 1) + b) // d
    if peak == 1:
        return rig + regular * n

    # Pack i+2 first appears when base_watts + a*x > (i+1)*d.
    # Its first night is floor((start + i*d)/a), using zero-based nights.
    start = d + a - (b - d + 1)
    first, rem = divmod(start, a)
    stride = (d + a // 2) // a
    delta = d - stride * a
    sign = period = phase = 0
    if delta:
        # Reflect negative errors using floor(-z/a) = -floor((z+a-1)/a).
        sign = 1 if delta > 0 else -1
        step = abs(delta)
        period = a // step
        phase = (rem if delta > 0 else a - 1 - rem) // step

    # Start with peak packs every night and remove the missing prefixes.
    packs = n * peak - _missing(peak - 1, first, stride, sign, period, phase)
    if peak <= limit:
        return rig + regular * packs
    # The volume discount covers every pack on qualifying nights.
    early = (start + (limit - 1) * d) // a
    full_price = early * limit - _missing(limit - 1, first, stride, sign, period, phase)
    return rig + reduced * packs + (regular - reduced) * full_price
