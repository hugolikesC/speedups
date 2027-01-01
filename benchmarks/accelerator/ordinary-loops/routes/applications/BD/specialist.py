"""Total pin cost by counting full digit runs and one partial run per place."""


def total(n, base, pair_fee, per_mm):
    """Sum over jig numbers below n, with no fee for omitted leading zeros.

    A pair at digit d has combined height d*(d+1). Summing this from
    digit zero through k-1 gives (k-1)*k*(k+1)//3 millimetres.
    """
    cycle_height = (base - 1) * base * (base + 1) // 3
    pairs = height = 0
    place = 1
    prefix, tail = n, 0
    while place < n:
        # Exactly the jigs from place through n-1 have this digit.
        # For height alone, padding the smaller jigs with zeros is harmless.
        pairs += n - place

        # n = (prefix * base + digit) * place + tail after splitting.
        # Each earlier digit in the last cycle has a full run of length
        # place. The current digit occurs only tail times in that cycle.
        prefix, digit = divmod(prefix, base)
        current = digit * (digit + 1)
        height += (prefix * cycle_height + (digit - 1) * current // 3) * place
        height += current * tail
        tail += digit * place
        place *= base
    return pair_fee * pairs + per_mm * height
