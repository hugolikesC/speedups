"""Count shared exhibition minutes by intersecting visits to the same booth."""

from math import gcd


def total(n, public_minutes, press_minutes, booths):
    fast, slow = sorted((public_minutes, press_minutes))
    if fast == slow or n <= fast:
        return n

    # Number visits from zero. Slow visit k can only share its booth with
    # fast visits k + q * booths. Relative to the start of slow visit k,
    # those visits start at offsets x = q * lap - k * drift.
    lap = fast * booths
    drift = slow - fast
    step = gcd(lap, drift)
    visits = lap // step
    repeats, tail = divmod(n, visits * slow)

    # After 'visits' slow visits the drift is a multiple of a fast lap.
    # The reduced drift is coprime to 'visits', so for each x = j * step
    # there is exactly one k per period solving
    # k * (-(drift // step)) == j modulo visits.
    inverse = pow(-(drift // step), -1, visits) if visits > 1 else 0
    whole = partial = 0

    # [x, x + fast) intersects [0, slow) exactly when -fast < x < slow.
    # This gives at most fast + slow - 1 offsets regardless of n. Even two
    # visits to the same booth during one long stop count separately.
    for j in range(-((fast - 1) // step), (slow - 1) // step + 1):
        x = j * step
        start = max(0, x)
        duration = min(slow, x + fast) - start
        whole += duration
        k = (j * inverse) % visits
        remaining = tail - (k * slow + start)
        if remaining > 0:
            partial += min(duration, remaining)
    return repeats * whole + partial
