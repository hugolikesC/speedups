"""Ribbon needed for a display of layered bookmark samples, in millimetres."""


SOURCE = "sum(2 * (base_mm + trim_mm) + (backing + overlay) * step_mm for backing in range(n) for overlay in range(backing))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("expected zero through a trillion catalogue lengths")
    profile, trim_mm = divmod(seed, 5)
    base_code, spacing = divmod(profile, 4)
    return {
        "n": n,
        "base_mm": 80 + 10 * (base_code % 12),
        "step_mm": 5 * (spacing + 1),
        "trim_mm": trim_mm,
    }


def direct(params):
    n = params["n"]
    base_mm = params["base_mm"]
    step_mm = params["step_mm"]
    trim_mm = params["trim_mm"]
    return sum(
        2 * (base_mm + trim_mm) + (backing + overlay) * step_mm
        for backing in range(n)
        for overlay in range(backing)
    )


def specialist(params):
    n = params["n"]
    last = n - 1
    # Pair each catalogue length with every other length exactly once.
    # The mean consumption per pair is the shortest cut plus the longest.
    end_sum = 2 * (params["base_mm"] + params["trim_mm"]) + last * params["step_mm"]
    return n * last // 2 * end_sum
