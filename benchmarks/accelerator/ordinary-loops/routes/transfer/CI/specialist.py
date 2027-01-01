"""Price the assembly schedule using one interval of overtime.

Weekly work and the excess over regular capacity are affine in the
zero-based week number. Only strictly positive excess earns a premium,
so the qualifying weeks form a prefix, suffix, full interval or empty
interval. Sum each line using the number of weeks and their index sum.
"""


def total(n, batches, extra_batches, hours_per_batch, regular_hours,
          extra_hours, hourly, premium):
    bill = 2_800_000
    if not n:
        return bill

    work = batches * hours_per_batch
    growth = extra_batches * hours_per_batch
    bill += hourly * (n * work + growth * (n * (n - 1) // 2))

    # Solve gap + change*i > 0 on [0, n). A tie earns no premium.
    gap = work - regular_hours
    change = growth - extra_hours
    lo, hi = 0, n
    if gap <= 0:
        if change <= 0:
            return bill
        lo = (-gap) // change + 1
        if lo >= n:
            return bill
    elif change < 0:
        hi = min(n, (gap - 1) // (-change) + 1)

    weeks = hi - lo
    indices = weeks * (lo + hi - 1) // 2
    return bill + premium * (weeks * gap + change * indices)
