"""Count minutes when a commuter train arrives as a pickup shuttle departs.

The station lists train arrivals in time order. The pickup desk offers the
latest departure first. Times are integer minutes from the start of service.
The seed varies the initial delays and the two intervals independently.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_train = rng.randrange(10)
    first_pickup = rng.randrange(10)

    # Keep derived clock values inside the parameter limit. For a longer
    # horizon use minute service and n itself as the shared upper boundary.
    # Each list then differs from n by at most nine entries.
    gap_limit = (10**7 - max(first_train, first_pickup)) // max(n, 1)
    if gap_limit == 0:
        return first_train, n, 1, n, first_pickup - 1, -1

    train_gap = min(rng.choice((3, 4, 5, 6, 8, 10)), gap_limit)
    pickup_gap = min(rng.choice((2, 3, 4, 6, 8, 10)), gap_limit)
    train_stop = first_train + n * train_gap
    last_pickup = first_pickup + (n - 1) * pickup_gap
    pickup_stop = first_pickup - pickup_gap
    return first_train, train_stop, train_gap, last_pickup, pickup_stop, -pickup_gap


def total(first_train, train_stop, train_gap, last_pickup, pickup_stop, pickup_step):
    arrivals = range(first_train, train_stop, train_gap)
    departures = range(last_pickup, pickup_stop, pickup_step)
    return sum(minute in departures for minute in arrivals)


def check(first_train, train_stop, train_gap, last_pickup, pickup_stop, pickup_step):
    # The descending schedule includes its upper endpoint and excludes its
    # lower one. In the overlap, coincidences repeat once per common period.
    low = max(first_train, pickup_stop + 1)
    stop = min(train_stop, last_pickup + 1)
    pickup_gap = -pickup_step
    period = train_gap
    while period % pickup_gap:
        period += train_gap
    for minute in range(low, min(stop, low + period)):
        if (minute - first_train) % train_gap == 0 and (last_pickup - minute) % pickup_gap == 0:
            return 1 + (stop - 1 - minute) // period
    return 0
