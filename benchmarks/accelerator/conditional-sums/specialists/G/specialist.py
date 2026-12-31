"""Exact budget for a linear monitor fade with talkback and a hard mute."""

from math import isqrt


def _area(stop, rise):
    """Half-gain energy before stop, in units of the squared rate."""
    t = stop if stop < rise else rise
    return t * (t - 1) * (2 * t - 1) // 6 + (stop - t) * t * t


def solve(params):
    n = params["n"]
    if n <= 1:
        return 0

    # Both quadratics are monic with integral roots. The talk interval
    # includes its roots. The mute interval excludes both of them.
    tb = params["talk_b"]
    mb = params["mute_b"]
    talk = isqrt(tb * tb - 4 * params["talk_c"]) + 1
    mute = isqrt(mb * mb - 4 * params["mute_c"]) - 1
    first = (1 - tb - talk) // 2
    cut = (1 - mb - mute) // 2

    rise = -params["rise_c"]
    rate = params["rate"]
    if first >= rise:
        # Both cues occur on the plateau. Count their lengths in ticks
        # and charge the entire opening separately at normal gain.
        peak = params["peak"]
        unit = peak * peak
        total = n - rise
        opening = 2 * rise * (rise - 1) * (2 * rise - 1) // 3 * rate * rate
    else:
        # Measure the same intervals in accumulated squared gain instead.
        talk_end = _area(first + talk, rise)
        mute_end = _area(cut + mute, rise)
        first = _area(first, rise)
        cut = _area(cut, rise)
        talk = talk_end - first
        mute = mute_end - cut
        total = _area(n, rise)
        unit = rate * rate
        opening = 0

    # Talkback starts no later than mute, so any overlap starts at cut.
    past_cut = first + talk - cut
    if past_cut > 0:
        talk -= mute if mute < past_cut else past_cut
    return opening + unit * (4 * (total - mute) - 3 * talk)
