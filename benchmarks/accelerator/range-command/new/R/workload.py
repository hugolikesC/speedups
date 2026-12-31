"""Total packed bytes for bottom-aligned crops covering one central marker."""

from random import Random


SOURCE = (
    "sum(header + (rise + 1) * (row_tag + pixel_bytes * (left + right + 1)) "
    "for left in range(n) for right in range(n) for rise in range(left + right + 1))"
)


def generate(seed, n):
    pick = Random(seed).choice
    return {
        "n": n,
        "header": pick((24, 32)),
        "row_tag": pick((0, 1, 2)),
        "pixel_bytes": pick((1, 2, 3, 4, 6, 8)),
    }


def direct(params):
    n = params["n"]
    header = params["header"]
    row_tag = params["row_tag"]
    pixel_bytes = params["pixel_bytes"]
    return sum(header + (rise + 1) * (row_tag + pixel_bytes * (left + right + 1))
               for left in range(n) for right in range(n) for rise in range(left + right + 1))


def specialist(params):
    n = params["n"]
    pairs = n * n
    # Sum width, width squared and width cubed over horizontal placements.
    widths = pairs * n
    squares = pairs * (7 * pairs - 1) // 6
    cubes = widths * (3 * pairs - 1) // 2
    # A placement of width w contributes w headers and w(w+1)/2 scanlines.
    return (params["header"] * widths
            + (params["row_tag"] * (squares + widths)
               + params["pixel_bytes"] * (cubes + squares)) // 2)
