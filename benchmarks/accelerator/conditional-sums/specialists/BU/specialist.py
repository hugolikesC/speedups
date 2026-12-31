"""Exact tournament booking total in cents for the venue's window tariffs."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    courts = params["courts"]
    extra = params["extra"]
    keys = params["key_fee"]
    if n == 1:
        return (courts + extra) * params["peak"] + keys

    # The monic heat polynomial has two integral roots. The peak
    # polynomial has the opposite leading sign. Use exclusive stops.
    hsum = -params["hb"]
    hspan = isqrt(hsum * hsum - 4 * params["hc"])
    first = (hsum - hspan) // 2
    stop = first + hspan + 1
    psum = params["pb"]
    pspan = isqrt(psum * psum + 4 * params["pc"])
    peak_first = (psum - pspan) // 2

    # The peak window starts inside the heats and ends no earlier.
    slots = courts * n + extra * (stop - first)
    premium = courts * (pspan + 1) + extra * (stop - peak_first)
    base = params["base"]
    ceiling = params["ceiling"]
    total = slots * (base - ceiling) + premium * (params["peak"] - base)

    # Restore any excess discount from the fully capped calculation.
    # Twice the sum of the shortfall on [a,b) is
    # (b-a) * (2*ceiling - step*(a+b-1)).
    step = params["step"]
    end = min(n, (ceiling + step - 1) // step)
    restore = courts * end * (2 * ceiling - step * (end - 1))
    if first < end:
        end = min(end, stop)
        restore += extra * (end - first) * (2 * ceiling - step * (first + end - 1))

    # Staff are included at both shift endpoints. Key dates are distinct.
    sb = params["sb"]
    outside = n - 1 - isqrt(sb * sb - 4 * params["sc"])
    return total + restore // 2 + outside * params["attendant"] + 2 * keys
