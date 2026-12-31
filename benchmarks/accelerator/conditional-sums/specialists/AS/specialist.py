"""Exact capacity for the museum's nested tour schedule."""

from math import isqrt


def solve(params):
    n = params["n"]
    charter = params["charter"]
    # With one slot the charters coincide. With two they occupy both slots.
    if n <= 2:
        return n * charter

    # The two discriminants are squares of endpoint differences.
    room_b = params["room_b"]
    wave_b = params["wave_b"]
    room_span = isqrt(room_b * room_b - 4 * params["room_c"])
    wave_span = isqrt(wave_b * wave_b + 4 * params["wave_c"])
    last = (room_span - room_b) // 2
    departure = (wave_span + wave_b) // 2

    gallery = room_span + 1
    # The two margins together have this many slots. Each nonempty
    # margin loses one endpoint because the coach window is open.
    margins = wave_span - room_span
    right = departure - last
    bonus = margins - (right > 0) - (margins > right)

    # Both test positions follow the early charter. The slot polynomial
    # therefore has the sign of the distance from the late charter.
    b = params["slot_b"]
    c = params["slot_c"]
    if last * (last + b) + c >= 0:
        gallery -= 1
    elif departure * (departure + b) + c > 0:
        bonus -= 1

    return (2 * charter + gallery * params["gallery"]
            + (n - 2 - gallery) * params["regular"] + bonus * params["extra"])
