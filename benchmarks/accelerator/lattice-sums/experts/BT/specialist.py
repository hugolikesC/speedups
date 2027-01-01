"""Squared loading errors with a faster moving crew cutoff.

Write c for cadence, D for delay and e=8*y-c*x for ordinary error.
Before the clocks cross, the cutoff z is y or y-1. If f=8*z-c*x and
W(e)=e*(e+D+8), the extra charge is D*(W(e)-W(f))/8. It is zero on
a tie and D*(2*e+D) otherwise. After the crossing there is no delay.
Thus the two moving phases can be corrected independently.
"""


def _changes(last, c, speed, phase, unit, start, end, bias):
    """Sum 2*j+bias over affected loads for each crossed eighth j.

    At phase h the error is 8*floor((c*x+h)/8)-c*x. Advancing h from
    j-1 to j changes it from j-8 to j only if x+c*j is divisible by 8,
    since c is odd and c*c is 1 modulo 8. Count that progression from
    the first affected load through last. A downward crossing removes
    the same change.
    """
    if speed > 0:
        # The last unaffected load at j is (unit*j-phase-1)//speed.
        j = start + 1
        count = end - start
        stride = unit + c * speed
        lower = stride * j - phase - 1
        divisor = 8 * speed
    else:
        # For a falling phase, equality at j is still unaffected.
        j = end + 1
        count = start - end
        stride = -unit - c * speed
        lower = stride * j + phase
        divisor = -8 * speed
    # Count multiples of eight after adding c*j to both endpoints.
    # The inner floor of the lower endpoint combines with division by 8.
    upper = last + c * j
    weight = 2 * j + bias
    change = weight * ((upper >> 3) - lower // divisor)
    # At most 19 crossings on either clock, regardless of n.
    for _ in range(1, count):
        upper += c
        lower += stride
        weight += 2
        change += weight * ((upper >> 3) - lower // divisor)
    return change if speed > 0 else -change


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Handle the short phase drift exactly, using one sum for a long tail."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    c = -no[4] // 16
    delay = yes[2] // 16
    if n <= 2:
        y = b // d
        e = 8 * y + (delay if y > q // r else 0)
        if n == 1:
            return e * e
        y = (a + b) // d
        f = 8 * y - c + (delay if y > (p + q) // r else 0)
        return e * e + f * f

    # The signed distance between clocks in cutoff ticks is gap-drift*x.
    # It starts at most half a slot wide. Strict lateness ends at zero.
    gap = 2 * b - q
    drift = p - 2 * a
    last = n - 1
    include_base = last * drift < gap
    if include_base:
        score = 0
    else:
        # Charge ordinary errors everywhere, then correct just the prefix.
        score = cubic(n, a, b, d, no)
        last = (gap - 1) // drift

    # Strip off c eighths per load. The leftover eighth phases are
    # floor((speed*x+b)/unit) and floor(((2*speed+drift)*x+q)/(2*unit)).
    unit = d // 8
    speed = a - c * unit
    h = b // unit
    lead = gap // (2 * unit)

    # Freeze both phases at their initial values h and h-lead. Over
    # eight loads, i=(c*x+h) mod 8 visits 0..7 once. The ordinary error
    # is h-i, and the first lead residues incur delay. Sum a full block
    # algebraically and keep at most four samples near a block boundary.
    block = lead * delay * (delay + 2 * h + 1 - lead)
    if include_base:
        block += 8 * h * h - 56 * h + 140
    blocks = (last + 5) >> 3
    tail = last + 1 - 8 * blocks
    score += blocks * block
    if tail:
        extra = 0
        for x in (range(tail) if tail > 0 else range(tail, 0)):
            i = (c * x + h) & 7
            e = h - i
            if include_base:
                extra += e * e
            if i < lead:
                extra += delay * (2 * e + delay)
        score += extra if tail > 0 else -extra

    # W(j)-W(j-8)=8*(2*j+D). With ordinary error included, an arrival
    # jump also adds j^2-(j-8)^2, giving (D+8)*(2*j+D-8).
    # Since last < 8*unit/drift, |speed| <= 31 and drift >= 17, the
    # two phase changes are bounded by ceil(8*31/17)=15 eighths and
    # ceil(4*(62/17+1))=19 eighths, even on the longest schedules.
    end = (speed * last + b) // unit
    if end != h:
        factor = delay + 8 if include_base else delay
        bias = delay - 8 if include_base else delay
        score += factor * _changes(last, c, speed, b, unit, h, end, bias)
    other = 2 * speed + drift
    end = (other * last + q) // (2 * unit)
    if end != h - lead:
        score -= delay * _changes(last, c, other, q, 2 * unit, h - lead, end, delay)
    return score
