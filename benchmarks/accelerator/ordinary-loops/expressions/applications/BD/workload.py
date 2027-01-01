"""Calculate the bill for a sequence of equal-sized print jobs.

The shop charges a base fee per job plus a wear surcharge set by the
printer's lifetime page counter after that job. Each started lot of pages
on the counter adds one increment to the job's surcharge. Fees and the
final bill are in millionths of a dollar, before rounding for payment.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    opening_pages = rng.randint(0, 250_000)
    pages_per_job = rng.randint(20, 240)
    lot_size = rng.choice((500, 1_000, 2_500, 5_000))
    base_fee = rng.randint(5, 35) * 10_000
    lot_fee = rng.randint(1, 6)
    return n, opening_pages, pages_per_job, lot_size, base_fee, lot_fee


def total(n, opening_pages, pages_per_job, lot_size, base_fee, lot_fee):
    bill = 0
    pages = opening_pages
    for _ in range(n):
        pages += pages_per_job
        bill += base_fee
        bill += lot_fee * ((pages + lot_size - 1) // lot_size)
    return bill


def check(n, opening_pages, pages_per_job, lot_size, base_fee, lot_fee):
    # Every job pays for the lots already full at the start.
    full_lots, partial = divmod(opening_pages, lot_size)
    bill = n * (base_fee + full_lots * lot_fee)

    # Count jobs past each further lot boundary. Ending exactly on a
    # boundary leaves the following lot unopened.
    for boundary in range(0, partial + n * pages_per_job, lot_size):
        jobs_at_or_below = max(0, (boundary - partial) // pages_per_job)
        bill += (n - jobs_at_or_below) * lot_fee
    return bill
