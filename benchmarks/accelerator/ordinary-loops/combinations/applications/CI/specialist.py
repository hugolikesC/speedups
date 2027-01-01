"""Count in-house brackets using two weekly production schedules.

Clip the seven daily requests at each shift capacity. From Monday through
a given endpoint, output is the number of complete weeks times one week's
production plus the days before the endpoint. Subtract the days before
the actual start, then carry the ending weekday into the next shift plan.
"""


def total(n, requests, start, divisor, old, new):
    change = n // divisor
    brackets = 0
    for days, capacity in ((change, old), (n - change, new)):
        if not days:
            continue
        week = [order if order < capacity else capacity for order in requests]
        weeks, stop = divmod(start + days, 7)
        brackets += weeks * sum(week) + sum(week[:stop]) - sum(week[:start])
        start = stop
    return brackets
