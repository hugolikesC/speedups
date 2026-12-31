"""Count samples from the three circular masks on one display row."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0

    inner = expr[6]
    outer = inner[6]
    center = -expr[3] // 2
    focus = -inner[3] // 2
    visible = isqrt(center * center - expr[4])
    square = focus * focus
    near = isqrt(square - inner[4])
    far = isqrt(square - outer[4])

    # The lens fits in the row and contains the focus. Overlap is limited
    # by either complete width or the two facing ends, counting both ends.
    width = 2 * visible + 1
    edge = visible + 1 - abs(focus - center)
    inside = min(width, 2 * near + 1, edge + near)
    shoulder = min(width, 2 * far + 1, edge + far)

    high, medium, low = inner[5], outer[5], outer[6]
    return width * low + shoulder * (medium - low) + inside * (high - medium)
