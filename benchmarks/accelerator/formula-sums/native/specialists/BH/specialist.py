"""Total daily crate rent and packing fees in integer cents.

The punnets form an arithmetic progression. For crate rent, round up by
adding size - 1 before division, then take out the first day's whole crates.
The remaining count is the sum of (a*x + b) // m for 0 <= x < n.

If a*n + b = k*m + r, threshold j*m is reached on exactly
((k-j)*m + r) // a days for 1 <= j <= k. Counting by thresholds swaps
the slope and divisor. Extracting whole terms from the new slope and
offset leaves the next Euclidean remainder as the slope. This requires
constant daily rates and the workload's initial 0 < growth < size.
"""


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    first = params["first"]
    a = params["growth"]
    m = params["size"]
    punnets = n * (2 * first + (n - 1) * a) // 2

    base, b = divmod(first + m - 1, m)
    crates = n * base
    while a:
        end = a * n + b
        if end < m + a:  # Even day n - 1 falls short of the first threshold.
            break
        n, r = divmod(end, m)
        step, rem = divmod(m, a)
        start, b = divmod(r, a)
        crates += n * (2 * start + (n - 1) * step) // 2
        m, a = a, rem

    return punnets * params["fee"] + crates * params["rent"]
