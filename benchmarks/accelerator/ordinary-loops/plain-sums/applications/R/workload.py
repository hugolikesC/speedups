"""Total the setup and waiting charges for a batch of queued jobs.

All jobs enter a device queue together. The first dispatch occurs after
a given wait, then the device starts one job at each fixed interval.
Each job costs three billing units for setup plus a rate in billing units
per microsecond spent waiting. The result is the batch cost in billing units.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    interval = rng.randint(1, 3)
    rate = rng.randint(1, 5)
    if distant:
        first += 10**10
    stop = first + n * interval
    return first, stop, interval, rate


def total(first, stop, interval, rate):
    return sum(3 + rate * wait for wait in range(first, stop, interval))


def check(first, stop, interval, rate):
    # Pair waits from opposite ends. Each pair sums to first + last.
    jobs = (stop - first) // interval
    last = stop - interval
    wait_sum = jobs * (first + last) // 2
    return 3 * jobs + rate * wait_sum
