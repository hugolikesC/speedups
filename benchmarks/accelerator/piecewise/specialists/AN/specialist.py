"""Total joules for the shrinking rectangular LED backdrop."""

from math import isqrt


def solve(n, expr):
    _, lighting, drive = expr
    _, area, watts = lighting
    extra = area[2][2]
    dim_rows = n - watts[4]
    dim, bright = watts[5], watts[6]

    # Six times the tile count for heights 1 through h is
    # h * (h + 1) * (2*h + 1 + 3*extra). Only the shortest heights dim.
    offset = 1 + 3 * extra
    all_tiles = n * (n + 1) * (2 * n + offset)
    dim_tiles = dim_rows * (dim_rows + 1) * (2 * dim_rows + offset)
    light = (bright * all_tiles - (bright - dim) * dim_tiles) // 6

    # On the cue domain b - 2*x is positive. Two controllers are needed
    # exactly when b - 2*x exceeds the integer square root below.
    b = -drive[3]
    root = isqrt(b * b - 4 * drive[4])
    dual_count = (b - root + 1) // 2
    return light + dual_count * drive[5] + (n - dual_count) * drive[6]
