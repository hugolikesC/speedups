"""Quote rehearsal bookings that might finish after a studio closes.

The planner considers n possible durations, from the planned run through
n-1 additional minutes. Closing is measured in minutes from the start.
The crew needs a fixed reset period to hand the room back. Returning it
exactly at closing still qualifies for the ordinary rental rate.

A late booking needs a steward for the entire rehearsal and incurs a
flat lockup fee. Rates are cents per rehearsal minute. Reset time affects
the deadline but is not billed. Sum the quotes in cents as the numerator
of an average over equally likely durations.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    planned = rng.choice((45, 60, 75, 90, 120))
    reset = rng.choice((5, 10, 15, 20))
    # Place closing inside the window of possible handover times.
    third = max(0, n - 1) // 3
    grace = rng.randint(third, 2 * third)
    params = dict(n=n, planned=planned, reset=reset,
                  closing=planned + reset + grace,
                  rental=rng.randint(60, 150), steward=rng.randint(25, 65),
                  lockup=100 * rng.randint(10, 50))
    source = ("sum((rental + steward) * (planned + x) + lockup "
              "if planned + x + reset > closing else rental * (planned + x) "
              "for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    planned = params["planned"]
    reset = params["reset"]
    closing = params["closing"]
    rental = params["rental"]
    staffed = rental + params["steward"]
    lockup = params["lockup"]
    total = 0
    for x in range(n):
        minutes = planned + x
        if minutes + reset > closing:
            total += staffed * minutes + lockup
        else:
            total += rental * minutes
    return total
