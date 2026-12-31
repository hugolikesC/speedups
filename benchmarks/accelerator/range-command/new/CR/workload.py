"""Material mass of a catalogue of low display plinths with edge facing."""

SOURCE = (
    "sum((height + 1) * (density * (length + 1) * (width + 1) + facing * (cover + 1)) "
    "for length in range(n) for width in range(length + 1) "
    "for height in range(width + 1) for cover in range(length + width + 2))"
)


def generate(seed, n):
    if not 0 <= n <= 10**12:
        raise ValueError("n must be between zero and one trillion")
    return {
        "n": n,
        "density": 360 + (89 * seed + 43) % 521,
        "facing": 7 + (11 * seed + 3) % 24,
    }


def direct(params):
    n = params["n"]
    density = params["density"]
    facing = params["facing"]
    return sum(
        (height + 1) * (density * (length + 1) * (width + 1) + facing * (cover + 1))
        for length in range(n)
        for width in range(length + 1)
        for height in range(width + 1)
        for cover in range(length + width + 2)
    )


def specialist(params):
    n = params["n"]
    # At length L, summing over all widths gives L(L+1)(L+2)/120 times
    # L*(27*L*L+14*L-1) for volume and (31*L*L+27*L+2) for facing area.
    # Total core volume and facing area share n(n+1)(n+2)(n+3).
    # Their respective denominators are 2520 and 720.
    outer = n * (n + 3)
    volume_factor = ((81 * n + 130) * n + 9) * n - 10
    area_factor = (31 * n + 51) * n + 8
    weighted = 2 * params["density"] * volume_factor + 7 * params["facing"] * area_factor
    return outer * (outer + 2) * weighted // 5040
