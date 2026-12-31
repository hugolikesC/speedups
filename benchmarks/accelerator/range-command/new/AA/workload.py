"""Inspection head travel across vertical gutters on a set of proof sheets."""

SOURCE = "sum(2 * (first_mm + gutter * pitch_mm) for primary in range(n) for secondary in range(primary + 1) for gutter in range(primary + secondary + 1))"


def generate(seed, n):
    choices, size = divmod(seed, 13)
    choices, gap = divmod(choices, 4)
    width_mm = 30 + 5 * size
    half_gap_mm = 1 + gap
    margin_mm = 5 + choices % 9
    return {
        "n": n,
        "first_mm": margin_mm + width_mm + half_gap_mm,
        "pitch_mm": width_mm + 2 * half_gap_mm,
    }


def direct(params):
    n = params["n"]
    first_mm = params["first_mm"]
    pitch_mm = params["pitch_mm"]
    return sum(
        2 * (first_mm + gutter * pitch_mm)
        for primary in range(n)
        for secondary in range(primary + 1)
        for gutter in range(primary + secondary + 1)
    )


def specialist(params):
    n = params["n"]
    # Each sheet has g gutters and contributes 2*first*g + pitch*g*(g-1).
    # Sum the two symmetric polynomials over half the square plus half
    # its diagonal, keeping the common denominator until the final step.
    return n * (n + 1) * (
        12 * n * params["first_mm"] + (n - 1) * (7 * n + 2) * params["pitch_mm"]
    ) // 12
