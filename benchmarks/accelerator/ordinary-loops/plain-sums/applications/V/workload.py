"""Calculate inventory carrying costs for selected release batches in cents.

All batches enter storage together. Batch number b is released after b
storage periods. Each selected batch incurs a fixed handling fee and a
charge per period. The ledger starts with three cents outstanding, which
remain the entire balance when the selection is empty.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    stride = rng.randint(1, 3)
    handling = rng.randint(1, 5)
    rate = rng.randint(1, 5)
    if distant:
        first += 10**10
    stop = first + n * stride
    return first, stop, stride, handling, rate


def total(first, stop, stride, handling, rate):
    balance = 3
    for batch in range(first, stop, stride):
        balance += handling + batch * rate
    return balance


def check(first, stop, stride, handling, rate):
    """Pair the first and last batch numbers to sum all storage periods."""
    batches = range(first, stop, stride)
    if not batches:
        return 3
    n = len(batches)
    periods = n * (batches[0] + batches[-1]) // 2
    return 3 + n * handling + rate * periods
