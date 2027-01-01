"""Charge for trimming equal rolls from a rotary loom's continuous pattern.

The first cut lies a signed number of centimetres from a pattern boundary.
Each roll spans a whole number of repeats plus a signed shift in centimetres.
At every cut the mill bills a flat fee in cents and the value of the fabric
trimmed back to the last complete repeat, priced in cents per centimetre.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    repeat_cm = rng.randint(24, 96)
    span = min(24, repeat_cm // 2)
    shift_cm = rng.choice((-1, 1)) * rng.randint(1, span)
    first_cm = rng.randint(-span, span)
    cut_fee = rng.randint(3, 15)
    cents_per_cm = rng.randint(1, 6)
    return n, shift_cm, first_cm, repeat_cm, cut_fee, cents_per_cm


def total(n, shift_cm, first_cm, repeat_cm, cut_fee, cents_per_cm):
    return sum(
        cut_fee + cents_per_cm * ((shift_cm * i + first_cm) % repeat_cm)
        for i in range(n)
    )


def check(n, shift_cm, first_cm, repeat_cm, cut_fee, cents_per_cm):
    tail_cm = first_cm
    waste_cm = 0
    for _ in range(n):
        # Both offsets are at most half a repeat, so one correction suffices.
        if tail_cm < 0:
            tail_cm += repeat_cm
        elif tail_cm >= repeat_cm:
            tail_cm -= repeat_cm
        waste_cm += tail_cm
        tail_cm += shift_cm
    return n * cut_fee + waste_cm * cents_per_cm
