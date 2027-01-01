"""Two staffing decisions for a science museum."""

from random import Random as _Random


def _admissions(seed):
    draw = _Random(seed).randint
    return draw(3, 18), draw(1, 5), draw(2, 9), draw(2, 12)


def curve(seed, n):
    """Estimate visitor-minutes in the entrance queue before and after reinforcement."""
    initial, growth, drain, join = _admissions(seed)
    # At the start of minute join the queue still holds initial + growth*join.
    rising = ("+", initial, ("*", growth, "x"))
    intercept = initial + (growth + drain) * join
    falling = ("-", intercept, ("*", drain, "x"))
    remaining = ("if", ">", 0, -drain, intercept, falling, 0)
    return n, ("if", "<", 0, 1, -join, rising, remaining)


def curve_direct(seed, n):
    """Update the line one minute at a time as another ticket desk opens."""
    queue, growth, drain, join = _admissions(seed)
    waiting = 0
    for minute in range(n):
        waiting += queue
        if minute < join:
            queue += growth
        else:
            queue = max(0, queue - drain)
    return waiting


def _workshop(seed):
    draw = _Random(seed).randint
    return draw(2, 6), draw(2, 5), draw(8, 16), draw(20, 35), draw(2, 5)


def rounded(seed, n):
    """Total instructor-minutes for workshops adding one team each session."""
    teams, size, limit, lab, talk = _workshop(seed)
    # A partial group of pupils also needs an instructor. Every instructor
    # stays through the lab and one short presentation by each team.
    offset = teams * size + limit - 1
    minutes = lab + teams * talk
    return n, size, offset, limit, (0, 0, minutes, 0, talk, 0, 0, 0, 0, 0)


def rounded_direct(seed, n):
    """Staff each session by headcount, then add the presentation time."""
    teams, size, limit, lab, talk = _workshop(seed)
    total = 0
    for session in range(n):
        groups = teams + session
        staff, extra = divmod(groups * size, limit)
        if extra:
            staff += 1
        total += staff * (lab + groups * talk)
    return total
