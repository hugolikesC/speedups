"""Budget the tile color maps in a pattern browser's preview library.

A patch is x+1 tiles wide and y+1 tall. It has x vertical and y horizontal
interior seams. Each design is solid or splits at one seam into two
different colors. For each first color, there is one solid fill and a
choice of any other color at every seam. Store one byte per tile per
design and total the bytes across all eligible patch sizes.

The browser must be able to show two upright copies and a quarter-turned
copy side by side or stacked. The strip limits are in tile pitches. The
designer also asks for a minimum number of distinct split locations.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # The largest scale, 48 percent of n+h, fits the parameter limit.
    # On small canvases allow space for at least three single tiles.
    across = max(3, (n + h) * rng.randint(40, 48) // 100)
    down = max(3, (n + h) * rng.randint(40, 48) // 100)
    params = {
        "n": n,
        "h": h,
        "colors": rng.randint(3, 24),
        "across": across,
        "down": down,
        "seams": min(across, down) * rng.randint(12, 23) // 100,
    }
    source = (
        "sum((colors * (x + 1) * (y + 1)) * (1 + (colors - 1) * (x + y)) "
        "for x in range(n) for y in range(h) "
        "if (2 * (x + 1) + (y + 1) <= across) "
        "and ((x + 1) + 2 * (y + 1) <= down) and (x + y >= seams))"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    across, down = params["across"], params["down"]
    seams, colors = params["seams"], params["colors"]
    if not n or not h:
        return 0
    others = colors - 1
    total = 0
    for x in range(n):
        width = x + 1
        pair = 2 * width
        if pair + 1 > across or width + 2 > down:
            break
        row = colors * width
        # Start at the first height with enough seams. Both strips
        # only grow as the height increases.
        for y in range(max(0, seams - x), h):
            height = y + 1
            if pair + height > across or width + 2 * height > down:
                break
            total += row * height * (1 + others * (x + y))
    return total
