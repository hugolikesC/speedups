"""Squared gain budget for a rehearsal monitor send."""

from random import Random


SOURCE = (
    "sum((0 if mute_a*x*x + mute_b*x + mute_c < 0 else "
    "(rate*rate*x*x if rise_a*x*x + rise_b*x + rise_c < 0 else peak*peak) * "
    "(1 if talk_a*x*x + talk_b*x + talk_c <= 0 else 4)) for x in range(n))"
)


def generate(seed, n):
    """Schedule an opening fade, a talkback cue and a hard mute."""
    rng = Random(seed)
    rise = rng.randint(8, 60)
    rate = rng.randint(2, 18)
    talk_first = n * rng.randint(14, 32) // 100
    talk_last = n * rng.randint(44, 64) // 100
    cut = rng.randint(38, 80)
    mute_start = n * cut // 100
    mute_stop = n * (cut + rng.randint(4, 14)) // 100
    # For integer x a strict test between start - 1 and stop selects
    # [start, stop), including the case of an empty mute.
    return {
        "n": n,
        "rate": rate,
        "peak": rate * rise,
        "rise_a": 0,
        "rise_b": 1,
        "rise_c": -rise,
        "talk_a": 1,
        "talk_b": -(talk_first + talk_last),
        "talk_c": talk_first * talk_last,
        "mute_a": 1,
        "mute_b": -(mute_start - 1 + mute_stop),
        "mute_c": (mute_start - 1) * mute_stop,
    }


def direct(params):
    n = params["n"]
    rate = params["rate"]
    peak = params["peak"]
    rise_a = params["rise_a"]
    rise_b = params["rise_b"]
    rise_c = params["rise_c"]
    talk_a = params["talk_a"]
    talk_b = params["talk_b"]
    talk_c = params["talk_c"]
    mute_a = params["mute_a"]
    mute_b = params["mute_b"]
    mute_c = params["mute_c"]
    return sum((0 if mute_a*x*x + mute_b*x + mute_c < 0 else (rate*rate*x*x if rise_a*x*x + rise_b*x + rise_c < 0 else peak*peak) * (1 if talk_a*x*x + talk_b*x + talk_c <= 0 else 4)) for x in range(n))
