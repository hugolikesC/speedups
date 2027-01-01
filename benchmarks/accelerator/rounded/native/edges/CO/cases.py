"""Cubic weights with every coefficient at its positive or negative limit."""


def cases():
    limit = 10**15
    unit = 10**6
    positive = (unit,) * 10
    negative = (-unit,) * 10

    # Hold a long sequence of strip reductions fixed. Each one-sign change
    # isolates a different monomial, including the mixed cubic terms.
    shared = (limit, -498454011879264, limit, 806515533049393)
    rows = [(*shared, positive), (*shared, negative)]
    for i in range(10):
        signs = positive[:i] + (-unit,) + positive[i + 1:]
        rows.append((*shared, signs))

    # Negative y makes precisely the odd powers of y negative.
    aligned = tuple(-unit if k in (2, 4, 7, 9) else unit for k in range(10))
    opposed = tuple(-v for v in aligned)
    rows.extend((
        (1, limit, -limit, 1, opposed),
        (8, 0, 4096, 1, positive),
        (8, 0, -4096, 1, opposed),
        (8, -1, -40954, 10, aligned),  # Last numerator misses the guard by one.
        # The scaled sum of x cubed crosses 2**62 here.
        (2072, 0, 0, 1, positive),
        (2073, 0, 0, 1, positive),
        # At y = -x, linear and cubic terms cancel across the moment cutoff.
        (1 << 20, -1, 0, 1, positive),
        ((1 << 20) + 1, -1, 0, 1, positive),
        # Maximal positive and negative charges at the final position.
        (limit, limit, limit, 1, positive),
        (limit, -limit, -limit, 1, opposed),
        # Equal and just above half the divisor select opposite orientations.
        (limit, limit // 2, limit - 1, limit, negative),
        (limit, limit // 2 + 1, limit - 1, limit, negative),
    ))
    return tuple(rows)
