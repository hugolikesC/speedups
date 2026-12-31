"""Ribbon cut list for a hanging lattice in a stage set."""

SOURCE = (
    "sum(wrap + 2 * (drop + rise * level + stagger * strip)"
    " for level in range(n) for row in range(n) for column in range(n)"
    " for strip in range(row + column + 1))"
)


def generate(seed, n):
    """Choose a trim specification in whole millimetres."""
    if not 0 <= n <= 10**12:
        raise ValueError("unsupported lattice size")
    return {
        "n": n,
        "wrap": (30, 40, 50, 60)[seed % 4],
        "drop": (100, 125, 150, 180, 210)[seed % 5],
        "rise": (25, 40, 60)[seed % 3],
        "stagger": (4, 6, 8, 10, 12, 15, 18)[seed % 7],
    }


def direct(params):
    n = params["n"]
    wrap = params["wrap"]
    drop = params["drop"]
    rise = params["rise"]
    stagger = params["stagger"]
    return sum(wrap + 2 * (drop + rise * level + stagger * strip)
               for level in range(n) for row in range(n) for column in range(n)
               for strip in range(row + column + 1))


def specialist(params):
    n = params["n"]
    # Each level has n cubed strips. The mean level index is (n-1)/2.
    base = params["wrap"] + 2 * params["drop"] + (n-1) * params["rise"]
    # At (r,c), the sum of strip indices is (r+c)*(r+c+1)/2.
    # Summing over the square, all levels and both tails gives this factor.
    return n**3 * (6*n*base + params["stagger"] * (n-1) * (7*n+1)) // 6
