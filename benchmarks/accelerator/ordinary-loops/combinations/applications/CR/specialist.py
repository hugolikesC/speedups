"""Count appointments by splitting the calendar into two fixed rosters.

Each whole week visits every weekday once. A second copy of the capped
week lets a partial week cross Sunday in one slice. The roster change
keeps the calendar running, even when the old roster covers zero days.
"""


def _accepted(days, start, capacity, requests):
    if not days:
        return 0
    weeks, extra = divmod(days, 7)
    week = [count if count < capacity else capacity for count in requests]
    accepted = weeks * sum(week)
    if extra:
        accepted += sum((week * 2)[start:start + extra])
    return accepted


def total(n, divisor, old, new, start, requests):
    change = n // divisor
    next_start = (start + change) % 7
    return (_accepted(change, start, old, requests)
            + _accepted(n - change, next_start, new, requests))
