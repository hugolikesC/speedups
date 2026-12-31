"""Total mass-distance for indexed rotations of joined display chains."""

from random import Random


SOURCE = "sum(((main+1)*main_g + (trim+1)*trim_g + 2*pin_g) * (finish-start) * pitch_mm for main in range(n) for trim in range(main+1) for finish in range(main+trim+2) for start in range(finish))"


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "main_g": rng.randint(6, 24),
        "trim_g": rng.randint(4, 18),
        "pin_g": rng.randint(1, 4),
        "pitch_mm": rng.randint(10, 32),
    }


def direct(params):
    n = params["n"]
    main_g = params["main_g"]
    trim_g = params["trim_g"]
    pin_g = params["pin_g"]
    pitch_mm = params["pitch_mm"]
    return sum(
        ((main+1)*main_g + (trim+1)*trim_g + 2*pin_g) * (finish-start) * pitch_mm
        for main in range(n)
        for trim in range(main+1)
        for finish in range(main+trim+2)
        for start in range(finish)
    )


def specialist(params):
    n = params["n"]
    # Power sums of main run length a from 1 through n.
    t = n * (n + 1)
    s1 = t // 2
    s2 = s1 * (2*n + 1) // 3
    s3 = s1 * s1
    s4 = s2 * (3*t - 1) // 5
    s5 = s3 * (2*t - 1) // 3

    # For trim length b, all forward distances sum to C(a+b+1, 3).
    # Summing over b gives D4 = C(2a+2, 4) - C(a+2, 4). Weighting
    # by b instead gives (2-a)*D4 + 4*D5 with the analogous D5.
    travel = (15*s4 + 14*s3 - 3*s2 - 2*s1) // 24
    main_travel = (15*s5 + 14*s4 - 3*s3 - 2*s2) // 24
    trim_travel = 2*travel - main_travel + (31*s5 - 35*s3 + 4*s1) // 30
    return params["pitch_mm"] * (
        params["main_g"] * main_travel
        + params["trim_g"] * trim_travel
        + 2 * params["pin_g"] * travel
    )
