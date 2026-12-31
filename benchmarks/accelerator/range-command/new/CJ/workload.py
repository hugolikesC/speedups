"""Control total for a scale model layout quotation grid."""

from random import Random


SOURCE = (
    "sum(mount_cents + tile_cents * (length + 1) * (width + 1) "
    "+ panel_cents * (last - first + 1) "
    "for length in range(n) for width in range(length + 1) "
    "for last in range(length + width + 2) for first in range(last + 1))"
)


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "mount_cents": rng.randint(60, 360),
        "tile_cents": rng.randint(8, 45),
        "panel_cents": rng.randint(12, 85),
    }


def direct(params):
    n = params["n"]
    mount_cents = params["mount_cents"]
    tile_cents = params["tile_cents"]
    panel_cents = params["panel_cents"]
    return sum(mount_cents + tile_cents * (length + 1) * (width + 1)
               + panel_cents * (last - first + 1)
               for length in range(n) for width in range(length + 1)
               for last in range(length + width + 2) for first in range(last + 1))


def specialist(params):
    n = params["n"]
    # For dimensions x >= y, m = x + y, there are m(m+1)/2 spans.
    # Their combined length is m(m+1)(m+2)/6. Each resulting summand
    # is symmetric, so take half the full square plus half its diagonal.
    # The counts below share a factor n(n+1)(n+2)/720.
    scale = n * (n + 1) * (n + 2)
    mounts = 30 * (7 * n + 5)
    tiles = ((85 * n + 204) * n + 83) * n - 12
    panels = 30 * ((3 * n + 9) * n + 4)
    cost = (params["mount_cents"] * mounts
            + params["tile_cents"] * tiles
            + params["panel_cents"] * panels)
    return scale * cost // 720
