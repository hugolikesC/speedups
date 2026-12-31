"""Count missing pixels when a screen animation shifts a cached viewport."""

from random import Random


SOURCE = (
    "sum(width * height - "
    "(width - (pan if pa*x*x + pb*x + pc > 0 else 0) "
    "- (pan_extra if qa*x*x + qb*x + qc <= 0 else 0)) * "
    "(height - (lift if ra*x*x + rb*x + rc > 0 else 0) "
    "- (lift_extra if sa*x*x + sb*x + sc <= 0 else 0)) "
    "for x in range(n))"
)


def generate(seed, n):
    rng = Random(seed)
    width, height = rng.choice(((1280, 720), (1440, 900), (1920, 1080),
                                (2560, 1440), (3840, 2160), (1080, 1920)))
    last = max(0, n - 1)
    left = last * rng.randint(2, 14) // 100
    right = last * rng.randint(57, 77) // 100
    bottom = last * rng.randint(24, 44) // 100
    top = last * rng.randint(82, 98) // 100
    # The continuous peak of (x-L)(R-x) is (R-L)^2 / 4. Round the
    # threshold upward to the first integer reaching the chosen percentage.
    pan_threshold = max(1, ((right-left)**2 * rng.randint(45, 82) + 399) // 400)
    lift_threshold = max(1, ((top-bottom)**2 * rng.randint(45, 82) + 399) // 400)
    grid = rng.choice((1, 2, 4, 8))
    return {
        "n": n, "width": width, "height": height,
        "pan": grid * rng.randint(1, 6), "pan_extra": grid * rng.randint(2, 8),
        "lift": grid * rng.randint(1, 4), "lift_extra": grid * rng.randint(1, 6),
        "pa": -1, "pb": left + right, "pc": -left * right,
        "qa": 1, "qb": -left - right, "qc": left * right + pan_threshold,
        "ra": -1, "rb": bottom + top, "rc": -bottom * top,
        "sa": 1, "sb": -bottom - top, "sc": bottom * top + lift_threshold,
    }


def direct(params):
    n = params["n"]
    width, height = params["width"], params["height"]
    pan, pan_extra = params["pan"], params["pan_extra"]
    lift, lift_extra = params["lift"], params["lift_extra"]
    pa, pb, pc = params["pa"], params["pb"], params["pc"]
    qa, qb, qc = params["qa"], params["qb"], params["qc"]
    ra, rb, rc = params["ra"], params["rb"], params["rc"]
    sa, sb, sc = params["sa"], params["sb"], params["sc"]
    return sum(
        width * height -
        (width - (pan if pa*x*x + pb*x + pc > 0 else 0)
         - (pan_extra if qa*x*x + qb*x + qc <= 0 else 0)) *
        (height - (lift if ra*x*x + rb*x + rc > 0 else 0)
         - (lift_extra if sa*x*x + sb*x + sc <= 0 else 0))
        for x in range(n)
    )
