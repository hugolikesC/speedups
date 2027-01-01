"""Inspection time against budget for a production run of laminated panels.

Each panel receives gloss readings. Inspectors also test adhesion on a
trim coupon from the first and last panels. Positive seconds mean overrun,
negative seconds mean unused inspection time.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    first = draw(1, n // 4)
    last = n - 1 - draw(1, n // 4)
    startup = draw(7, 10)
    routine = draw(1, 3)
    shutdown = draw(4, 6)
    seconds = draw(3, 9)
    allowance = (routine + 1) * seconds
    peel_seconds = draw(45, 180)

    # The stable section includes both first and last. At either end
    # of the run, changes in roller temperature justify extra readings.
    ends = ("if", "<", 0, 1, -first, startup, shutdown)
    samples = ("if", "<=", 1, -first-last, first*last, routine, ends)
    gloss = ("-", ("*", samples, seconds), allowance)

    # x*(n-1-x) vanishes only on the first and last panels.
    peel = ("if", "==", -1, n-1, 0, peel_seconds, 0)
    return n, ("+", gloss, peel)


def direct(n, expr):
    _, gloss, peel = expr
    _, timed, allowance = gloss
    _, samples, seconds = timed
    routine, ends = samples[5], samples[6]
    first = -ends[4]
    last = -samples[3] - first
    startup, shutdown = ends[5], ends[6]
    peel_seconds = peel[5]

    elapsed = 0
    for panel in range(n):
        if panel < first:
            readings = startup
        elif panel <= last:
            readings = routine
        else:
            readings = shutdown
        elapsed += readings * seconds
        if panel == 0 or panel == n - 1:
            elapsed += peel_seconds
    return elapsed - allowance * n
