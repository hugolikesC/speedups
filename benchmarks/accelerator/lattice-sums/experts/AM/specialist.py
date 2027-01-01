"""Sum mismatches by the integer row boundaries between the print heads.

Measure offsets from the nominal position p*x/q in units of 1/q row.
One head starts ahead and drifts down relative to nominal, the other up.
While the gap is below one row the floors differ iff there is a single
integer row k strictly above the lower position and at or below the higher.
Its offset j = q*k - p*x is integral. Only a bounded set of offsets can
occur, even when the two calibrations have a very long joint period.
"""

from math import isqrt


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    if n == 1:
        # At x=0 one head selects the guard row, the other selects row 0.
        return 2*yes[0] if b < 0 else yes[0]
    u, v, r = right
    q2 = yes[0]
    p, q = isqrt(yes[6]), isqrt(q2)

    # The falling offset is (h-e*x)/D and the rising one (g+f*x)/E.
    # Black's deviation is j when black leads and j-q when black trails.
    D, E = d // q, r // q
    h, g = b, v
    e, f = p*D-a, u-p*E
    adjust = 0
    if b < 0:
        D, E, h, g, e, f = E, D, v, b, -f, -e
        adjust = q

    # From the first gap of q units in the new direction, every line
    # disagrees. Clip the single-boundary calculation before that point.
    # The relative rate is at most 24.25/2**24 + 20.25/10**7
    # rows per line, less than 2**-18. Shorter runs cannot get there.
    stop = n
    if n > 1 << 18:
        stop = min(n, (q*D*E + h*E - g*D - 1) // (f*D + e*E) + 1)
    last = stop - 1
    fall = (h - e*last) // D
    rise = (g + f*last) // E
    step = q-p
    twice = 0

    # Before the crossing, g/E < j <= h/D gives at most six candidates.
    # Both inequalities tighten with x. Only compute a cutoff for a
    # constraint which has failed by the last sample. Since p = q +/- 1,
    # the condition q | (j+p*x) selects x = (q-p)*j modulo q.
    for j in range(g // E + 1, h // D + 1):
        hi = last
        if j > fall:
            hi = (h - j*D) // e
        if j <= rise:
            hi = min(hi, (j*E - g - 1) // f)
        first = (step*j) % q
        count = (hi - first) // q + 1
        deviation = j - adjust
        twice += count * (2*(first+1) + (count-1)*q) * (q2 + deviation*deviation)

    # After the crossing, the same boundaries give suffixes instead.
    # The gap is still below one row, so at most q <= 12 offsets qualify.
    # Count backwards from the last eligible sample in each progression.
    if rise > fall:
        adjust = q - adjust
        for j in range(fall + 1, rise + 1):
            excluded = max((h - j*D) // e, (j*E - g - 1) // f)
            end = last - (last - step*j) % q
            count = (end - excluded - 1) // q + 1
            deviation = j - adjust
            twice += count * (2*(end+1) - (count-1)*q) * (q2 + deviation*deviation)

    if n == stop:
        return twice // 2

    # Translate x=stop+t and black row y=whole+w. The remaining charge
    # is (s+t)*(q² + (q*w-p*t-rem)²), requiring just one cubic sum.
    whole, rem = divmod(p*stop, q)
    s = stop + 1
    base = q2 + rem*rem
    dx, dy = 2*p*rem, -2*q*rem
    tail = (s*base, base+s*dx, s*dy, dx+s*yes[3], dy+s*yes[4], s*q2,
            yes[6], yes[7], q2, 0)
    return twice // 2 + cubic(n-stop, a, a*stop+b-whole*d, d, tail)
