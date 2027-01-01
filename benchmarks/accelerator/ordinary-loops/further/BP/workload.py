"""Measure how long a ticket machine holds payments before sending a batch.

A test sale arrives every few seconds. The reference is a known batch cutoff
in seconds from the start of the test. Earlier batches have negative indices.
The machine closes a batch before accepting a sale at the same instant.
The sum of squared waits is used to calculate the root mean square delay.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cadence = rng.randint(7, 41)
    interval = rng.choice((60, 90, 120, 180, 240, 300))
    reference = rng.randint(1, 360)
    return n * cadence, cadence, interval, reference


def total(stop, cadence, interval, reference):
    squared_waits = 0
    for second in range(0, stop, cadence):
        batch = (second - reference) // interval
        wait = reference + (batch + 1) * interval - second
        squared_waits += wait ** 2
    return squared_waits


def check(stop, cadence, interval, reference):
    # Rewind to the first cutoff strictly after the initial sale.
    cutoff = reference
    while cutoff > interval:
        cutoff -= interval

    # Empty the queue at each cutoff and record the waits for that batch.
    sale = 0
    result = 0
    while sale < stop:
        while sale < cutoff and sale < stop:
            delay = cutoff - sale
            result += delay * delay
            sale += cadence
        cutoff += interval
    return result
