"""Calculate a workshop's total labor charge in cents over a run of weeks.

The shop spends the same number of hours on setup every week. Its weekly
job count grows by a fixed amount, and each job takes a fixed number of
hours. Both prices are in cents per hour and cover setup as well as jobs.
The parameter weeks_at_old_rate counts the weeks before the price change.
It can range from zero to the full run.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    setup_hours = rng.randint(1, 4)
    initial_jobs = rng.randint(5, 20)
    added_jobs = rng.randint(1, 3)
    hours_per_job = rng.randint(1, 3)
    weeks_at_old_rate = rng.randint(0, n)
    old_rate = 25 * rng.randint(96, 180)
    new_rate = old_rate + 25 * rng.randint(4, 20)
    return (n, setup_hours, initial_jobs, added_jobs, hours_per_job,
            weeks_at_old_rate, old_rate, new_rate)


def total(weeks, setup_hours, initial_jobs, added_jobs, hours_per_job,
          weeks_at_old_rate, old_rate, new_rate):
    charge = 0
    for week in range(weeks):
        jobs = initial_jobs + week * added_jobs
        hours = setup_hours + jobs * hours_per_job
        rate = old_rate if week < weeks_at_old_rate else new_rate
        charge += hours * rate
    return charge


def check(weeks, setup_hours, initial_jobs, added_jobs, hours_per_job,
          weeks_at_old_rate, old_rate, new_rate):
    """Sum the arithmetic progression of labor hours on each side of the change."""
    first_hours = setup_hours + initial_jobs * hours_per_job
    growth = added_jobs * hours_per_job

    def prefix_hours(count):
        return count * (2 * first_hours + (count - 1) * growth) // 2

    before = prefix_hours(weeks_at_old_rate)
    after = prefix_hours(weeks) - before
    return before * old_rate + after * new_rate
