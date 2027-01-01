"""Sum courier staging fees in constant time.

The first arrival is at period minus arrival. Each period from there
has one occupied stretch of delay minutes, then an empty bench. A stretch
of t minutes costs t base fees plus t * (t - 1) // 2 increments. This
requires an initially empty bench and pickup before the next arrival.
"""


def total(params):
    period = params["period"]
    arrival = params["arrival"]
    elapsed = params["n"] - (period - arrival)
    if elapsed <= 0:
        return 0

    delay = arrival - params["pickup"]
    cycles, tail = divmod(elapsed, period)
    if tail > delay:
        tail = delay  # No charge from the pickup minute onward.

    occupied = cycles * delay
    increments = (occupied * (delay - 1) + tail * (tail - 1)) // 2
    return (occupied + tail) * params["base"] + increments * params["extra"]
