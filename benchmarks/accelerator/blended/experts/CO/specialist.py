"""Sum weighted Huber drift by counting prefixes above each pixel level."""


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    knee = expr[2][7][1]
    first = b // d
    if n == 1:
        return knee * (2 * first - knee)

    # W(t), the sum of weights before t, is t during warm-up, then
    # t + (t-warm)*(t-warm+1)/2. Beyond the cap it is affine.
    weights = expr[1]
    warm = -weights[5]
    drift = -a
    last = (b - drift * (n - 1)) // d
    cap_at = n  # No prefix in this call needs the cap unless reset below.
    if n <= warm:
        if first == last:
            return n * knee * (2 * first - knee)
        if last == first - 1:
            # Even the second level is above the knee (first >= 6).
            early = (b - first * d) // drift + 1
            return knee * (n * (2 * last - knee) + 2 * early)
        mass = n
    else:
        recent = weights[7]
        if recent[0] == "if" and n > -recent[5]:
            cap_at = -recent[5]
            cap = recent[7]
            rebate = (cap - 1) * (warm + cap_at) // 2
            mass = cap * n - rebate
        else:
            mass = n + (n - warm) * (n - warm + 1) // 2
        if first == last:
            return mass * knee * (2 * first - knee)

    # Clamp y from below at base for now. Any tail below -knee starts
    # after warm-up, since the initial offset is at least 6 and the
    # drift is below half a pixel. If capped, extend the explicit levels
    # through the last uncapped row so the tail has constant weight.
    base = last
    if last < -knee:
        base = -knee
        if cap_at < n:
            before_cap = (b - drift * (cap_at - 1)) // d
            if before_cap < base:
                base = before_cap
    twice = 2 * knee
    if base >= knee:
        score = mass * knee * (2 * base - knee)
    elif base <= -knee:
        score = mass * knee * (-2 * base - knee)
    else:
        score = mass * base * base

    # Each increment L(j)-L(j-1) applies precisely where y >= j.
    # There are at most 13 steps down to -knee, or 14 through the
    # last uncapped row (x <= 31 and drift/d <= 9/20).
    # Solve b - drift*x >= j*d. Adding drift counts x=0 as well.
    numerator = b - first * d + drift
    for j in range(first, base, -1):
        t = numerator // drift
        numerator += d
        if t > cap_at:
            weight = cap * t - rebate
        elif t > warm:
            weight = t + (t - warm) * (t - warm + 1) // 2
        else:
            weight = t
        delta = twice if j > knee else -twice if j <= -knee else 2 * j - 1
        score += delta * weight
    if base == last:
        return score

    # The remaining loss is 2*knee*(base-y). On the tail starting
    # at 'start', base-y is 1 + floor((drift*i + phase)/d), with
    # i counted from zero and phase between zero and drift-1.
    start, rem = divmod(numerator, drift)
    size = n - start
    q = base - last - 1
    if q <= 1 or d % drift == 0:
        # The q complete runs have equal width if there is at most one
        # or the spacing is integral. From q+1 copies of the tail weight
        # subtract its prefixes at width, 2*width, ..., q*width using
        # the sums of j and j^2. The last run can be partial.
        width = (d + rem) // drift
        span = q * width
        if cap_at < n:
            excess = cap * (q + 1) * (2 * size - span) // 2
        else:
            offset = 2 * (start - warm) + 3
            excess = (q + 1) * (
                6 * size * (offset + size) - span * (3 * offset + 2 * span + width)
            ) // 12
    else:
        phase = drift - rem - 1
        w = cap if cap_at < n else start - warm + 2
        slope = 0 if cap_at < n else 1
        excess = total(size, drift, phase, d, (w, slope, w, 0, slope, 0, 0, 0, 0, 0))
    return score + twice * excess
