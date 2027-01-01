"""Quote assembly work in cents for n weeks after tooling a production line.

The contractor charges $28,000 for tooling even if production never starts.
Weekly batch orders and available regular crew hours grow independently.
Every hour earns the base rate, with a half-rate premium on overtime.
Scenarios vary the starting workload, crew schedule and hourly price.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    batches = rng.randint(15, 48)
    extra_batches = rng.randint(1, 5)
    hours_per_batch = rng.randint(2, 8)
    regular_hours = 40 * rng.randint(2, 9)
    extra_hours = 4 * rng.randint(0, 8)
    hourly = 100 * rng.randint(32, 68)
    return (n, batches, extra_batches, hours_per_batch, regular_hours,
            extra_hours, hourly, hourly // 2)


def total(n, batches, extra_batches, hours_per_batch, regular_hours,
          extra_hours, hourly, premium):
    bill = 2_800_000
    for i in range(n):
        orders = batches + extra_batches * i
        work = orders * hours_per_batch
        capacity = regular_hours + extra_hours * i
        overtime = work - capacity if work > capacity else 0
        bill += work * hourly + overtime * premium
    return bill


def check(n, batches, extra_batches, hours_per_batch, regular_hours,
          extra_hours, hourly, premium):
    """Sum the hours from the endpoints and count back from peak overtime."""
    tooling = 28000 * 100
    if n == 0:
        return tooling
    first = batches * hours_per_batch
    last = (batches + (n - 1) * extra_batches) * hours_per_batch
    hours = n * (first + last) // 2

    # The gap between work and capacity can rise, fall or stay constant.
    peak = max(0, first - regular_hours, last - regular_hours - (n - 1) * extra_hours)
    step = abs(extra_batches * hours_per_batch - extra_hours)
    weeks = min(n, (peak + step - 1) // step) if step else n
    excess = weeks * peak - step * weeks * (weeks - 1) // 2
    return tooling + hourly * hours + premium * excess
