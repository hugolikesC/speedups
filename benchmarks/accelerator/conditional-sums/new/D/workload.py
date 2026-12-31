"""Cut length for three rows of openings in an acrylic display panel."""

from random import Random


SOURCE = (
    "sum((4 * square if mid_a*x*x + mid_b*x + mid_c > 0 else 0) "
    "+ (4 * (slot_w + slot_h) if side_a*x*x + side_b*x + side_c > 0 else 0) "
    "+ (2 * (fix_w + fix_h) if end_a*x*x + end_b*x + end_c == 0 else 0) "
    "for x in range(n))"
)


def generate(seed, n):
    if type(seed) is not int or type(n) is not int:
        raise TypeError("integer seed and column count required")
    if not 0 <= n <= 10**15:
        raise ValueError("column count out of range")

    rng = Random(seed)
    # Express centre positions in half pitches. Column x has horizontal
    # displacement 2*x - span from the centre of the artwork.
    span = n - 1
    radius = max(1, n * rng.randint(25, 45) // 100)
    offset = (3 * radius + 3) // 4
    centre = span * span - radius * radius
    return {
        "n": n,
        "mid_a": 4, "mid_b": -4 * span, "mid_c": centre,
        "side_a": 4, "side_b": -4 * span, "side_c": centre + offset * offset,
        "end_a": 1, "end_b": -span, "end_c": 0,
        "square": rng.randint(6, 12),
        "slot_w": rng.randint(10, 18), "slot_h": rng.randint(3, 6),
        "fix_w": rng.randint(8, 14), "fix_h": rng.randint(4, 7),
    }


def direct(params):
    n = params["n"]
    mid_a, mid_b, mid_c = params["mid_a"], params["mid_b"], params["mid_c"]
    side_a, side_b, side_c = params["side_a"], params["side_b"], params["side_c"]
    end_a, end_b, end_c = params["end_a"], params["end_b"], params["end_c"]
    square = params["square"]
    slot_w, slot_h = params["slot_w"], params["slot_h"]
    fix_w, fix_h = params["fix_w"], params["fix_h"]
    return sum((4 * square if mid_a*x*x + mid_b*x + mid_c > 0 else 0)
               + (4 * (slot_w + slot_h) if side_a*x*x + side_b*x + side_c > 0 else 0)
               + (2 * (fix_w + fix_h) if end_a*x*x + end_b*x + end_c == 0 else 0)
               for x in range(n))
