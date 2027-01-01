"""Signed cubic totals with denominators close to the input limit."""


def cases():
    limit = 10**15
    plus = (0, 0, 0, 0, 0, 0, 333333, 999999, 999999, 333333)
    minus = (0, 0, 0, 0, 0, 0, 333333, -999999, 999999, -333333)
    cube = (0, 0, 0, 0, 0, 0, 0, 0, 0, -1000000)
    mixed = (-1000000, 999999, -999998, 999997, -999996, 999995,
             -999994, 999993, -999992, 999991)

    # Here y is exactly -x+t or x+t. Large cubic terms cancel.
    jobs = [(limit, slope, offset, limit, weights)
            for slope, weights in ((-limit, plus), (limit, minus))
            for offset in (-1, 0, limit)]

    # Cross the direct loop cutoff and the narrow power sum cutoff.
    for n in (7, 8, 9, 2**20 - 1, 2**20, 2**20 + 1):
        jobs.append((n, -(limit - 1), limit - 2, limit, cube))

    # Both sides of the reflection threshold, including the even tie.
    for d in (limit, limit - 37):
        for shift in (-1, 0, 1):
            jobs.append((limit, d // 2 + shift - d, -limit, d, mixed))

    # r*(n-1)+s lies just below, on or above a multiple of 2**64.
    # The two sets choose opposite signs of the residual floor.
    r = 2**48
    n = limit - limit % 2**16
    for s in (r - 1, r, r + 1):
        jobs.append((n, r - limit, s - limit, limit, mixed))
        jobs.append((n, -r, -s - 1, limit, mixed))
    return tuple(jobs)
