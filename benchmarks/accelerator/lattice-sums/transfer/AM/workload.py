"""Score a printer's two grid conversions on a synthetic registration page.

Output line x nominally samples artwork at P*x/Q source rows. The black
head uses a binary feed calibration and the color head a decimal one.
Their positions have opposite starting offsets and small, opposite pitch
errors. Each head selects the row at or below its position by rounding
down. Row -1 is a guard row just above the local origin.

When the selected rows y and z disagree, the inspection score charges
one squared source row plus the squared deviation of black row y from
the nominal position. Multiply by Q² for integer units and by the line
number x+1 to prioritize misregistration farther down the page. Agreement
costs zero. The score is a synthetic measure of inspection priority.

The offsets of 1/8 to 1/4 row shrink by at most 0.003 row in the first
1000 lines. In each block of Q lines the nominal position visits every
fraction j/Q. The heads disagree at fraction zero and agree at the
fraction closest to 1/2. Q is at most 12. The two continuous positions
cross later, since the head starting ahead advances more slowly.
Their relative drift is under 3.5 source rows per million lines, so
they remain within half a row throughout the first 200,000 lines.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    p, q = rng.choice(((4, 5), (5, 4), (5, 6), (6, 5),
                       (9, 10), (10, 9), (11, 12), (12, 11)))
    # Tick counts per 1/Q of a source row.
    binary = 1 << 24
    decimal = 10**7
    d, r = q * binary, q * decimal
    sign = rng.choice((-1, 1))
    b = sign * rng.randint(d // 8, d // 4)
    v = -sign * rng.randint(r // 8, r // 4)

    # The binary numerator stays odd and the decimal numerator stays
    # coprime to five. The joint period is a multiple of 2**24 * 5**7.
    a = p * binary - sign * (2 * rng.randint(6*q, 12*q) + 1)
    u = p * decimal + sign * (10 * rng.randint(q, 2*q) + 1)
    # (x+1) * (q² + (q*y - p*x)²)
    yes = (q*q, q*q, 0, p*p, -2*p*q, q*q, p*p, -2*p*q, q*q, 0)
    return n, (a, b, d), "!=", (u, v, r), yes, (0,)*10


def direct(n, left, rel, right, yes, no):
    """Step both heads in their own ticks and score mismatched lines."""
    a, black, d = left
    u, color, r = right
    assert rel == "!="
    p, q = isqrt(yes[6]), isqrt(yes[0])
    score = 0
    for x in range(n):
        y = black // d
        if y != color // r:
            deviation = q*y - p*x
            score += (x+1) * (yes[0] + deviation*deviation)
        black += a
        color += u
    return score
