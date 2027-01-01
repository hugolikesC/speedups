"""Mirror pairs around a zero crossing in a rounded linear trend."""


def cases():
    # Mirrored numerators sum to 96, so the floors sum to zero.
    # The charge (x - 100 + 2*y)**3 is odd about the middle sample.
    a = -9_999_999_999_999
    cube = (-1_000_000, 30_000, 60_000, -300, -1200, -1200, 1, 6, 12, 8)
    centered = (201, a, 48 - 100 * a, 97, cube)

    # Opposite nonintegral quotients give opposite values of 2*y+1.
    # Only the endpoints reach integers, namely -53 and 53. Their
    # shifted cubes sum to (1-106)**3 + (1+106)**3.
    shifted = (1, 0, 6, 0, 0, 12, 0, 0, 0, 8)
    endpoints = (128, 106, -127 * 53, 127, shifted)

    # Each level y from -k to k fills a band of d positions. Pair
    # equal offsets in levels j and -j. The cubic charges cancel.
    # The x*y difference contributes 2*d*j*j at each of d offsets.
    k, d = 200_000_000_000, 2048
    mixed = (0, 0, 0, 0, 1, 0, 0, 0, 0, 1_000_000)
    bands = ((2 * k + 1) * d, 1, -k * d, d, mixed)
    band_sum = 2 * d * d * (k * (k + 1) * (2 * k + 1) // 6)

    # The numerators run through opposite odd numbers. The charge
    # (2*y+1)**3 - (2*y+1) cancels except at exact multiples of d.
    # Each pair of integral quotients +/-j leaves 24*j*j. There are
    # q positive odd j, whose squares sum to q*(4*q*q-1)/3.
    n, d = 10**15, 2_000_003
    q = ((n - 1) // d + 1) // 2
    odd = (0, 0, 4, 0, 0, 12, 0, 0, 0, 8)
    descending = (n, -2, n - 1, d, odd)

    return (
        ("centered", centered, 0),
        ("endpoints", endpoints, 2 + 24 * 53**2),
        ("bands", bands, band_sum),
        ("descending", descending, 8 * q * (4 * q * q - 1)),
    )
