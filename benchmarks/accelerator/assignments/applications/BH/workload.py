"""Count stitches formed while knitting a widening panel with fixed borders."""

NAMES = ("panel", "border", "add_now", "add_next", "formed", "rows")
SOURCE = (
    "panel += add_now\n"
    "formed += panel + 2 * border\n"
    "add_now, add_next = add_next, add_now\n"
    "rows += 1"
)


def generate(seed):
    """Return a saved position after zero to 240 completed rows."""
    pattern, extra_pair = divmod(seed, 2)
    width, edge = divmod(pattern, 4)
    cast_panel = 5 + 2 * (width % 11)
    border = 2 + edge
    gain = 2 + 2 * extra_pair
    rows = seed % 241
    pairs, odd = divmod(rows, 2)

    # Shaping rows come first in each pair. Each added stitch remains live.
    shaped = pairs + odd
    panel = cast_panel + gain * shaped
    formed = rows * (cast_panel + 2 * border) + gain * shaped * (pairs + 1)
    add_now, add_next = (0, gain) if odd else (gain, 0)
    return panel, border, add_now, add_next, formed, rows


def direct(state, ticks):
    panel, border, add_now, add_next, formed, rows = state
    for _ in range(ticks):
        panel += add_now
        formed += panel + 2 * border
        add_now, add_next = add_next, add_now
        rows += 1
    return panel, border, add_now, add_next, formed, rows
