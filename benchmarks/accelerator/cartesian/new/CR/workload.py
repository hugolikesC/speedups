"""Evaluate repeated two-point calibrations of a plant nursery climate probe."""

from random import Random


def _improvement(channel):
    temperature = ("col", 0, 0)
    probe = ("col", 0, channel)
    reference = ("col", 0, channel + 1)
    cold = ("col", 1, channel)
    warm = ("col", 1, channel + 1)

    # Both channels use the temperature available to the deployed probe.
    # Keep the interpolation denominator of 200 in each residual.
    bias = (
        "+",
        ("*", ("-", 350, temperature), cold),
        ("*", ("-", temperature, 150), warm),
    )
    twice_raw = ("*", 400, ("-", probe, reference))
    # The reduction in squared error is b times (2e - b).
    return "*", bias, ("-", twice_raw, bias)


def generate(seed, n):
    """Return paired nursery observations, bench trials and a signed score."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    # One instrument has a stable offset and drift across the chamber settings.
    temp_zero = rng.randint(2, 5)
    temp_rise = rng.randint(1, 4)
    rh_zero = rng.randint(-25, -12)
    rh_rise = rng.randint(12, 30)

    observations = []
    for _ in range(n):
        # Warmer daytime readings tend to be drier. Misting also leaves
        # a small wetting error on the humidity probe.
        day = rng.randrange(3) != 0
        mist = rng.randrange(5) == 0
        t_ref = rng.randint(210, 330) if day else rng.randint(160, 230)
        rh_ref = 875 - 3 * (t_ref - 160) // 2 + rng.randint(-40, 40)
        if mist:
            rh_ref += 30
        offset = t_ref - 150
        t = t_ref + temp_zero + (temp_rise * offset + 100) // 200 + rng.randint(-2, 2)
        rh = rh_ref + rh_zero + (rh_rise * offset + 100) // 200 + rng.randint(-5, 5)
        if mist:
            rh += 8
        observations.append((t, t_ref, rh, rh_ref))

    trials = []
    for _ in range((n + 7) // 8):
        # Each bench session shares a reference offset across both anchors.
        t_base = temp_zero + rng.randint(-4, 4)
        rh_base = rh_zero + rng.randint(-16, 16)
        trials.append((
            t_base + rng.randint(-2, 2),
            t_base + temp_rise + rng.randint(-2, 2),
            rh_base + rng.randint(-6, 6),
            rh_base + rh_rise + rng.randint(-6, 6),
        ))

    expression = ("+", ("*", 25, _improvement(0)), _improvement(2))
    return (tuple(observations), tuple(trials)), expression
