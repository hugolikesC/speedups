"""Exact painting cost for a run of decimal locker plaques."""


def total(n, cents_per_digit):
    """Count painted digits by removing padding from equal-width labels.

    With fewer than two plaques there is no number to paint. Otherwise,
    pad all n labels to the width of the last one. At place 10**k exactly
    the first 10**k labels have padding, including the blank plaque zero.
    These counts form a geometric series. The shop still charges for zeros
    that follow the first nonzero digit.
    """
    if n < 2:
        return 0
    width = len(str(n - 1))
    padding = (10 ** width - 1) // 9
    return (n * width - padding) * cents_per_digit
