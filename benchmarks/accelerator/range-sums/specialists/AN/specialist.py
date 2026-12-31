"""Total lead length for the triangular tiers of a gallery display."""


def solve(bounds, expr):
    """Sum the gallery's affine cut lengths over lamp <= row <= tier."""
    n = bounds[0][0]
    _, row_start, sideways = expr
    _, tier_start, lengthwise = row_start
    _, allowance, vertical = tier_start

    # The four gaps from zero to n-1 share the same total. The tier
    # covers three gaps, the row two and the lamp one.
    spacing = 3 * vertical[1] + 2 * lengthwise[1] + sideways[1]
    return n * (n + 1) * (n + 2) * (4 * allowance + (n - 1) * spacing) // 24
