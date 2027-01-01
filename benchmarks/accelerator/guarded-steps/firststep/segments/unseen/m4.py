"""Count equal odd judging panel sizes of at least three and find the largest feasible one."""


def solve(seed, n):
    options = 0
    largest = 0
    for i in range(n):
        size = 2 * i + 3
        if seed % size == 0:
            options += 1
            largest = size
    return options, largest


def control(seed, n):
    from math import isqrt
    odd = seed // (seed & -seed)
    limit = 2 * n + 1
    count = largest = 0
    for small in range(1, min(isqrt(odd), limit) + 1, 2):
        if odd % small:
            continue
        if small >= 3:
            count += 1
            largest = max(largest, small)
        big = odd // small
        if big != small and big <= limit:
            count += 1
            largest = max(largest, big)
    return count, largest
