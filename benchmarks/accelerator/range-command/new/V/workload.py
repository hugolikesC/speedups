"""Total wire length in millimetres for a set of stepped light displays."""

SOURCE = (
    "sum(tail_mm + x * pitch_x + y * pitch_y + z * pitch_z "
    "for edge in range(n) for x in range(edge + 1) for y in range(edge + 1) "
    "for z in range(x + y + 1))"
)


def generate(seed, n):
    """Choose a connector allowance and three grid spacings in millimetres."""
    return {
        "n": n,
        "tail_mm": 60 + 5 * ((7 * seed + 2) % 19),
        "pitch_x": 25 + 5 * ((3 * seed + 1) % 11),
        "pitch_y": 25 + 5 * ((5 * seed + 3) % 13),
        "pitch_z": 20 + 5 * ((4 * seed + 2) % 9),
    }


def direct(params):
    n = params["n"]
    tail_mm = params["tail_mm"]
    pitch_x = params["pitch_x"]
    pitch_y = params["pitch_y"]
    pitch_z = params["pitch_z"]
    return sum(
        tail_mm + x * pitch_x + y * pitch_y + z * pitch_z
        for edge in range(n)
        for x in range(edge + 1)
        for y in range(edge + 1)
        for z in range(x + y + 1)
    )


def specialist(params):
    n = params["n"]
    triangle = n * (n + 1) // 2
    lights = triangle * triangle
    # The three coordinate sums agree over the complete set of displays.
    steps_per_axis = n * (n - 1) * (n + 1) * (7 * n * n + 10 * n + 2) // 60
    spacing = params["pitch_x"] + params["pitch_y"] + params["pitch_z"]
    return lights * params["tail_mm"] + steps_per_axis * spacing
