"""Score a resampled cue track with at most one general floor sum.

Let gap=-a and b=q*d+r. Offset q-j first occurs at cue
t(j) = 1 + floor((r+(j-1)*d)/gap) for j >= 1. No levels are skipped.
All scene and tolerance boundaries fall within the first 18 drops.
Pack those crossing times into one integer. Two adjacent digits of the
second cumulative sum suffice to recover each short sum of squares.
"""

from math import isqrt


# Base B=2**32. From the low end, ONES has 18 ones and RAMP has 1..18.
_MASK = (1 << 32) - 1
_ONES = ((1 << (32 * 18)) - 1) // _MASK
_RAMP = ((18 << (32 * 18)) - _ONES) // _MASK
_OFFSETS = 1001 * (_RAMP - _ONES)
_DIGITS = 511 * _ONES
_SQUARE = (0, 0, 0, 0, 0, 1, 0, 0, 0, 0)


def _prefix(k, level, q, sums):
    # For h=q-level, W(h) = sum((h+1-j)*t(j), j=1..h). The difference
    # W(h)-W(h-1) sums the crossing times. Each crossing contributes
    # ((q-j+1)**2 - (q-j)**2)*t(j) above the final level's baseline.
    shift = (q - level) << 5
    current = (sums >> (shift + 32)) & _MASK
    prior = (sums >> shift) & _MASK
    return k*level*level + (2*level+1)*current - (2*level-1)*prior


def _scene(value, k, start, stop, before, bonus, extra):
    if k <= start:
        return value
    if k >= stop:
        return value + bonus
    return value + extra * (value - before)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    severity = expr[2][2]
    penalty = severity[6]
    if type(penalty) is tuple:
        early, late = penalty[6], penalty[7]
    else:
        early = late = penalty

    q, r = divmod(b, d)
    gap = -a
    last = (b - gap * (n - 1)) // d
    if n <= 10:
        start = stop = 10  # No scene can begin before cue ten.
        extra = 0
    else:
        scene = expr[1]
        span = isqrt(scene[4]*scene[4] - 4*scene[5])
        start = (-scene[4] - span) // 2
        stop = start + span + 1
        extra = scene[6] - 1

    if last >= q - 1:
        # At most one drop. Both possible offsets exceed every tolerance.
        change = r // gap + 1 if last < q else n
        cost = n*q*q - (n-change)*(2*q-1)
        if n > start:
            end = min(stop, n)
            lower = max(0, end - max(change, start))
            cost += extra * ((end-start)*q*q - lower*(2*q-1))
        return late * cost

    # For each numerator z=r+gap+(j-1)*1001, z <= 18257. Rounding the
    # reciprocal up adds less than 1/gap since z*gap < 2**23. The integer
    # quotient fits in 9 bits, so products stay in separate 32-bit digits.
    numerators = _OFFSETS + (r + gap) * _ONES
    reciprocal = ((1 << 23) - 1) // gap + 1
    times = ((numerators * reciprocal) >> 23) & _DIGITS
    # Multiplying by RAMP gives W(1)..W(18) without carry, since even
    # 18*18*511 < B. Two zero digits supply W(-1) and W(0).
    sums = (times * _RAMP) << 64

    if q - last <= 18:
        whole = _prefix(n, last, q, sums)
    else:
        whole = total(n, a, b, d, _SQUARE)

    # Even the exclusive stop at 73 has at most ceil(73*240/1001) = 18
    # drops. Compute the extra scene contribution once for all prefixes.
    before = bonus = 0
    if n > start:
        before = _prefix(start, (b-gap*start)//d, q, sums)
        through = whole if n <= stop else _prefix(stop, (b-gap*stop)//d, q, sums)
        bonus = extra * (through - before)
    score = whole + bonus

    # The schedule is late, then within tolerance, then early. At the
    # first excluded cue of each prefix the new level has zero copies
    # inside that prefix, so it also works as the baseline in _prefix.
    tolerance = isqrt(-severity[5])
    if last > tolerance:
        return late * score
    end = (b - (tolerance+1)*d) // gap + 1
    value = _prefix(end, tolerance, q, sums)
    score += (late-1) * _scene(value, end, start, stop, before, bonus, extra)
    if last < -tolerance:
        end = (b + tolerance*d) // gap + 1
        value = _prefix(end, -tolerance-1, q, sums)
        within = _scene(value, end, start, stop, before, bonus, extra)
        score += (early-1) * (whole + bonus - within)
    return score
