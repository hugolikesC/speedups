"""Sum monthly storage charges by counting whole gigabytes and crossings.

Adding 999 MB before floor division bills each started GB, including a
zero charge for no usage. Remove whole units from the starting amount
and monthly change using an arithmetic series. In the remaining series
each crossed threshold contributes once for every month at or above it.
Counting those months gives another floor sum with a smaller divisor.
"""


def total(months, first_mb, growth_mb, cents_per_gb):
    if months <= 0:
        return 0
    if months == 1:
        return ((first_mb + 999) // 1000) * cents_per_gb

    n = months
    step = growth_mb
    start = first_mb + 999
    unit = 1000
    billed = 0
    while True:
        # Sum floor((step*i + start) / unit) for 0 <= i < n.
        rise, step = divmod(step, unit)
        base, start = divmod(start, unit)
        billed += n * (rise * (n - 1) + 2 * base) // 2

        end = step * n + start
        if end - step < unit:  # No crossing, including a zero step.
            break
        # Threshold j is reached in floor((end - j*unit) / step)
        # months. List these counts from the highest threshold down.
        n, start = divmod(end, unit)
        if step == 1:
            billed += n * (unit * (n - 1) + 2 * start) // 2
            break
        step, unit = unit, step

    return billed * cents_per_gb
