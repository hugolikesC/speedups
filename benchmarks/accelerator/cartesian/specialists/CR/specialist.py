"""Exact carton space for AA's fixed flat-pack desk expression."""


def solve(tables, expr):
    """Use AA's fixed formula and column order, described in README.md."""
    if not all(tables):
        return 0
    tops, legs, kits, pads = tables[:4]
    nt, nl, nk, np = len(tops), len(legs), len(kits), len(pads)

    # The panel volume cancels. No length * width * thickness sum is needed.
    length = width = thickness = lw = lt = wt = 0
    for x, y, core, skin in tops:
        t = core + 2 * skin
        length += x
        width += y
        thickness += t
        lw += x * y
        lt += x * t
        wt += y * t

    # Keep the common factors of two outside the loop.
    end = edge = corners = depth = end_z = edge_z = corners_z = 0
    for e, f, face, divider in pads:
        z = 2 * face + divider
        ef = e * f
        end += e
        edge += f
        corners += ef
        depth += z
        end_z += e * z
        edge_z += f * z
        corners_z += ef * z

    # Three sums over pairs of tops and padding options.
    area = np * lw + 2 * (length * edge + width * end + 2 * nt * corners)
    rim = 2 * (lt * edge + wt * end + 2 * thickness * corners)
    layers = lw * depth + 2 * (length * edge_z + width * end_z + 2 * nt * corners_z)

    plates = leg_volume = 0
    for shaft, side, plate, gauge in legs:
        plates += plate
        leg_volume += shaft * side * side + plate * plate * gauge

    kit_volume = 0
    for a, b, c, boxes in kits:
        kit_volume += a * b * c * boxes

    space = nk * (nl * (rim + layers) + plates * area)
    space -= nt * np * (4 * nk * leg_volume + nl * kit_volume)
    for unused in tables[4:]:
        space *= len(unused)
    return space
