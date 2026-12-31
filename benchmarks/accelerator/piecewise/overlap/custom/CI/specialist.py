"""Total glaze in grams for the generated bakery rack schedule."""

from math import isqrt


def solve(n, expr):
    # Generated racks satisfy 0 <= first <= before < last < after < n.
    _, trays, grams = expr
    _, _, _, b, c, full, partial = trays
    _, _, _, e, f, thick, light = grams

    # Each square root is a distance. Only the full range includes its ends.
    full_racks = isqrt(b * b - 4 * c) + 1
    thick_racks = isqrt(e * e + 4 * f) - 1

    # The overlap has last - before racks. The endpoint sums are -b and e.
    both = (full_racks + thick_racks - b - e) // 2
    extra = full - partial
    all_trays = n * partial + full_racks * extra
    thick_trays = thick_racks * partial + both * extra
    return all_trays * light + thick_trays * (thick - light)
