"""Calculate the total storage bill in cents over several months.

The first reading is the amount stored at the end of month one, in MB.
Each subsequent reading adds the same number of MB. The provider bills
each month separately at a fixed rate per started GB, using 1,000 MB
per GB. An empty account costs nothing that month.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_mb = rng.randint(0, 25_000)
    growth_mb = rng.randint(1, 2_000)
    cents_per_gb = rng.randint(2, 15)
    return n, first_mb, growth_mb, cents_per_gb


def total(months, first_mb, growth_mb, cents_per_gb):
    usage_mb = first_mb
    gb_months = 0
    for _ in range(months):
        gb_months += (usage_mb + 999) // 1000
        usage_mb += growth_mb
    return gb_months * cents_per_gb


def check(months, first_mb, growth_mb, cents_per_gb):
    bill = 0
    for month in range(months):
        usage_mb = first_mb + month * growth_mb
        # Charge once for the first MB of each occupied block.
        for _ in range(0, usage_mb, 1000):
            bill += cents_per_gb
    return bill
