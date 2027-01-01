"""Signed offsets on half and third units, including exact boundaries."""


def cases():
    limit = 10**15
    cutoff = 1 << 20
    dense = (10**6, -999999, 999983, 13, -27, 700001, -875321, 999989, -10**6, 10**6)
    count = (0, 0, -10**6, 0, 0, 0, 0, 0, 0, 0)
    linear = (0, 0, 1, 0, -999991, 10**6, 0, 0, 0, 0)
    result = []
    for d in (2, 3):
        edge = 4096 * d
        slope = (2 * edge) // 7 - 1
        falling = -cutoff + (3 - d)
        multiple = limit - limit % d
        # With y = floor((-x - 1) / d), the large cubic terms reduce
        # to (x + d*y)**3, whose base lies between -d and -1.
        cancel = (0, 0, 0, 0, 0, 0, 1, 3*d, 3*d*d, d**3)
        result.extend((
            (0, -limit, limit, d, dense),
            (8, slope, -edge, d, dense),
            (8, slope, -edge - 1, d, dense),
            (9, 0, -1, d, dense),
            (cutoff, falling, -(1 << 39), d, count),
            (cutoff + 1, falling, -(1 << 39), d, count),
            (cutoff, 1, -(1 << 39) + 1, d, dense),
            (limit, -1, -1, d, cancel),
            (limit, 1, -limit, d, linear),
            (limit - 1, multiple - 1, -limit, d, dense),
            (limit, -multiple, limit - 1, d, dense),
            (limit, -multiple + 1, limit, d, dense),
        ))
    return tuple(result)
