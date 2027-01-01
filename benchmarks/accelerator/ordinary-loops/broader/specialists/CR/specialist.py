"""Compute the workshop bill in cents using two weighted sums.

Hours grow linearly from the first week. Summing the rates and the
rate-weighted week indices directly takes a fixed number of arithmetic
operations regardless of how many weeks the bill covers.
"""


def total(weeks, setup_hours, initial_jobs, added_jobs, hours_per_job,
          weeks_at_old_rate, old_rate, new_rate):
    if weeks <= 0:
        return 0
    split = weeks_at_old_rate
    if split < 0:
        split = 0
    elif split > weeks:
        split = weeks

    later_rates = (weeks - split) * new_rate
    all_rates = split * old_rate + later_rates

    # Pair each period's week indices with their reverse. The index
    # sums are split - 1 at the old rate and split + weeks - 1 at the new.
    weighted_indices = ((split - 1) * all_rates + weeks * later_rates) // 2
    first_hours = setup_hours + initial_jobs * hours_per_job
    growth = added_jobs * hours_per_job
    return first_hours * all_rates + growth * weighted_indices
