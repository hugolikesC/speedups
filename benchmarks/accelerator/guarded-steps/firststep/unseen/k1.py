"""Count full paving stones and leftover millimeters along successive rows of a widening path."""


def solve(seed, n):
    first = 900 + seed % 1501
    growth = 2 + seed // 1501 % 76
    size = 80 + seed // 114076 % 171
    stones = 0
    remainder = 0
    for i in range(n):
        length = first + i * growth
        stones += length // size
        remainder += length % size
    return stones, remainder


def control(seed, n):
    base = 900 + seed % 1501
    slope = 2 + seed // 1501 % 76
    block = 80 + seed // 114076 % 171
    length = n * base + slope * n * (n - 1) // 2
    count = 0
    modulus = block
    # Peel off whole blocks, then count the remaining staircase by columns.
    while n:
        rows, slope = divmod(slope, modulus)
        fixed, base = divmod(base, modulus)
        count += rows * n * (n - 1) // 2 + fixed * n
        extent = n * slope + base
        if extent < modulus:
            break
        n, base = divmod(extent, modulus)
        slope, modulus = modulus, slope
    return count, length - count * block
