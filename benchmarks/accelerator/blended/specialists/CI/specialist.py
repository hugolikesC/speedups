"""Price brick deliveries by summing the rows missing each extra pack."""

from math import gcd


def solve(n, a, b, d, expr, total):
    """Sum fees, packs and chargeable travel without visiting each garden."""
    if not n:
        return 0
    _, subtotal, booking = expr
    _, price, carry = subtotal[2]
    small = booking[6]
    first = b // d
    last = (a * (n - 1) + b) // d
    if last == first:
        # The initial order fits the small tier (at most four packs).
        # A plateau lasts at most 12 rows, and at least 15 are free.
        return n * (small + price * first)

    # Pack j+1 is first needed at x = ceil(((j+1)*d - b) / a).
    # For a crossed booking limit j, this counts the rows in lower tiers.
    bias = d + a - b - 1
    free = 1 - carry[5]
    changes = last - first
    if changes == 1 and n <= free:
        # Even the larger order fits the minimum small limit of five.
        return n * (small + price * last) - price * ((first * d + bias) // a)

    fees = n * small
    limit = -booking[5]
    if last > limit:
        truck = booking[7]
        if isinstance(truck, tuple):
            upper = -truck[5]
            truck, lift = truck[6], truck[7]
            if last > upper:
                fees += (lift - truck) * (n - (upper * d + bias) // a)
        fees += (truck - small) * (n - (limit * d + bias) // a)

    # Give every garden the final order, then subtract each pack over
    # its missing prefix. Paid distances are consecutive from one.
    packs = n * last
    paid = n - free
    if paid < 0:
        paid = 0
    travel = last * paid * (paid + 1) // 2
    if changes <= 3:
        for j in range(first, last):
            length = (j * d + bias) // a
            packs -= length
            z = length - free
            if z > 0:
                travel -= z * (z + 1) // 2
        return fees + price * packs + carry[6][1] * travel

    # Advancing a/g pack levels shifts the boundary by d/g rows.
    # Take the last boundary of each class (at most seven), then sum
    # backwards until the prefix is empty. A zero endpoint is harmless.
    g = gcd(a, d)
    stride = d // g
    classes = a // g
    if classes > changes:
        classes = changes
    numerator = (last - 1) * d + bias
    stop = numerator - classes * d
    while numerator > stop:
        length = numerator // a
        numerator -= d
        k, low = divmod(length, stride)
        packs -= (k + 1) * (length + low) // 2

        # For z paid rows in a missing prefix subtract T(z)=z*(z+1)/2.
        # Expand sum T(low + i*stride), i=0..k, with span=k*stride.
        # Factoring out k+1 leaves just one division by 12 per class.
        z = length - free
        if z > 0:
            k, low = divmod(z, stride)
            span = z - low
            travel -= (k + 1) * (
                6 * z * (low + 1) + span * (2 * span + stride - 3)
            ) // 12
    return fees + price * packs + carry[6][1] * travel
