"""Count staffed minutes needing relief for a double-booked office clerk.

Reception and incoming mail rotate through the same roster in the same
order, starting with clerk zero. Each desk keeps its own handover interval
in minutes. Count a minute once when both desks assign the same clerk.
An empty shift has no conflicts and equal intervals conflict throughout.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    intervals = (15, 20, 30, 45, 60, 75, 90, 120)
    reception = rng.choice(intervals)
    mail = rng.choice(intervals)
    clerks = rng.randint(2, 10)
    return n, reception, mail, clerks


def total(n, reception, mail, clerks):
    return sum((minute // reception) % clerks == (minute // mail) % clerks
               for minute in range(n))


def check(n, reception, mail, clerks):
    # Walk from handover to handover. Both desks can change at once.
    front_clerk = mail_clerk = 0
    front_end, mail_end = reception, mail
    start = conflicts = 0
    while start < n:
        end = min(front_end, mail_end, n)
        if front_clerk == mail_clerk:
            conflicts += end - start
        if end == front_end:
            front_end += reception
            front_clerk += 1
            if front_clerk == clerks:
                front_clerk = 0
        if end == mail_end:
            mail_end += mail
            mail_clerk += 1
            if mail_clerk == clerks:
                mail_clerk = 0
        start = end
    return conflicts
