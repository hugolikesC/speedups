"""How many distinct tracks play before a fixed-skip playlist returns to the first track?"""


def solve(seed, n):
    size = 3 + seed % 2510
    stride = 2 + seed // 11 % 200
    slot = 0
    distinct = 0
    repeats = 0
    for i in range(n):
        if repeats == 0:
            distinct += 1
        slot = (slot + stride) % size
        if slot == 0:
            repeats += 1
    return slot, distinct, repeats


def control(seed, n):
    from math import gcd
    size = 3 + seed % 2510
    stride = 2 + seed // 11 % 200
    period = size // gcd(size, stride)
    return (n * stride) % size, min(period, n), n // period
