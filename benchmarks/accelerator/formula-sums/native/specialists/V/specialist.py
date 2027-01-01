"""Sum weekly dispatch fees for the shop's growing orders.

A fee applies when a*x**2 + b*x < gap, where gap is the initial
shortfall. The shop's positive a and b make the paid weeks a prefix.
Completing the square gives (2*a*x + b)**2 < b**2 + 4*a*gap.
Subtracting one before the integer square root excludes exact ties.
The fees in that prefix form an arithmetic progression. This shortcut
assumes the same weekly increments throughout the order schedule.
"""

from math import isqrt


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0

    boxes, price = params["boxes"], params["price"]
    gap = params["minimum"] - boxes * price
    if gap <= 0:
        return 0

    extra, rise = params["extra"], params["rise"]
    a = extra * rise
    b = boxes * rise + extra * price - params["step"]
    last = (isqrt(b * b + 4 * a * gap - 1) - b) // (2 * a)
    paid = min(n, last + 1)

    # Count all boxes that incur handling, starting with week zero.
    units = boxes * paid + extra * (paid * (paid - 1) // 2)
    return params["fee"] * paid + params["handling"] * units
