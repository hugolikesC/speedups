"""Cost one row of square wood inlays in a circular medallion."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # All dimensions use half a grid pitch, including the row height.
    outer = max(1, n * rng.randint(6, 9) // 10)
    inner = max(1, outer * rng.randint(3, 7) // 10)
    height = inner * rng.randint(0, 10) // 10
    maple = rng.randint(6, 12)
    walnut = rng.randint(17, 25)
    cherry = rng.randint(13, 16)

    # Horizontal displacement is 2*x + shift, even for a half-cell centre.
    shift = 1 - n
    base = shift * shift + height * height
    rim = ("if", "<", 0, 2, shift, walnut, cherry)
    wood = ("if", "<", 4, 4 * shift, base - inner * inner, maple, rim)
    return n, ("if", "<=", 4, 4 * shift, base - outer * outer, wood, 0)


def direct(n, expr):
    """Price the row from left to right using squared horizontal distances."""
    _, _, _, _, outer_offset, wood, _ = expr
    _, _, _, _, inner_offset, maple, rim = wood
    _, _, _, _, shift, walnut, cherry = rim
    centre_square = shift * shift
    outer_limit = centre_square - outer_offset
    inner_limit = centre_square - inner_offset
    total = 0
    for dx in range(shift, shift + 2 * n, 2):
        square = dx * dx
        if square <= outer_limit:
            if square < inner_limit:
                total += maple
            else:
                total += walnut if dx < 0 else cherry
    return total
