"""Price the full contract and the inclusive harvest window in constant work.

On days a through b, pairing day i with day a + b - i gives a combined
bay count of 2 * initial + daily * (a + b). Each day occurs twice in
these pairs, even the middle day of an odd interval. Sum both charges
at double value and halve once, keeping exact cents throughout.
"""


def total(n, initial, daily, peak, radius, callout, regular, premium):
    if n == 0:
        return 0
    last = n - 1
    twice_initial = 2 * initial
    doubled = n * (2 * callout + regular * (twice_initial + daily * last))

    # The radius is nonnegative, so the squared test includes both ends.
    start = peak - radius
    end = peak + radius
    if start < 0:
        start = 0
    if end > last:
        end = last
    if start <= end:
        paired_bays = twice_initial + daily * (start + end)
        doubled += (end - start + 1) * premium * paired_bays
    return doubled // 2
