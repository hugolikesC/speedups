"""Signed totals over quantized ramps. All sample numbers start at zero."""


def cases():
    # A sensor reports signed bins five ticks wide. At reflected sample
    # positions the tick readings add to four. Their bin numbers are
    # therefore opposites, and the odd calibration score cancels exactly.
    samples = 10**15 - 1
    mirror = (
        "Odd calibration",
        "sum(((2 * x + bias) // 5)**3 - 7 * ((2 * x + bias) // 5) for x in range(n))",
        {"n": samples, "bias": 3 - samples},
        0,
    )

    # Reduce 600 ticks per sample and 1020 ticks per division to 10/17.
    # At distances t either side of the central zero, the rounded readings
    # add to -1 unless 17 divides t, in which case they cancel.
    radius = 10**12 + 1
    divisions = (
        "Descending zero crossing",
        "sum((balance - 600 * x) // 1020 for x in range(n))",
        {"n": 2 * radius + 1, "balance": 600 * radius},
        radius // 17 - radius,
    )

    # A descending staircase has levels k through -k, each lasting m
    # samples. Weight by squared elapsed ticks after seven warmup ticks.
    # Sum of x times level is -m² times the sum of squared levels counted
    # once each. Reflection gives sum of x² times level as (n-1) times
    # that first moment. The constant 49 cancels and 14*x adds 14 more.
    k = 20_000_000_000_000
    m = 19
    n = (2 * k + 1) * m
    squares = k * (k + 1) * (2 * k + 1) // 3
    moment = (
        "Weighted descending plateaus",
        "sum((x + 7)**2 * ((origin - x) // span) for x in range(n))",
        {"n": n, "origin": (k + 1) * m - 1, "span": m},
        -(n + 13) * m * m * squares,
    )

    # A clock starts one tick late and gains one tick every period.
    # Subtracting the reference sample number leaves -1, 0, 1 for a
    # period each, then 2 on the last sample. Sum cubed timing errors.
    period = 333_333_333_333_333
    drift = (
        "One terminal carry",
        "sum((((pace * x - period) // period) - x)**3 for x in range(n))",
        {"n": 3 * period + 1, "pace": period + 1, "period": period},
        8,
    )

    # First moment of squared bin numbers about the middle sample.
    # Distances 3 and 6 cancel. At 1 and 2 the negative bin alone
    # contributes. At 4 and 5 the two squared bins differ by three.
    tilt = (
        "Asymmetric squared bins",
        "sum((x - mid) * ((x - mid) // 3)**2 for x in range(n))",
        {"n": 13, "mid": 6},
        -(1 + 2) - 3 * (4 + 5),
    )

    # Three positions in half ticks round down to -a, 0 and a-1 whole
    # ticks. The cubic terms of the two extreme readings almost cancel.
    a = 500_000_000_000_000
    extremes = (
        "Opposite half ticks",
        "sum(((swing * (x - 1)) // 2)**3 for x in range(n))",
        {"n": 3, "swing": 2 * a - 1},
        -3 * a * a + 3 * a - 1,
    )
    return mirror, divisions, moment, drift, tilt, extremes
