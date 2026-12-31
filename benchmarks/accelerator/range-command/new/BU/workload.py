"""Mass transported along candidate watering runs in a triangular nursery."""


SOURCE = (
    "sum(pitch_cm * (cart_g + dose_g * (left + right + 1 - step)) "
    "for row in range(n) for left in range(row + 1) "
    "for right in range(row + 1) for step in range(left + right + 1))"
)


def generate(seed, n):
    """Choose an empty cart mass, a water dose and the distance between pots."""
    if not 0 <= n <= 10**12:
        raise ValueError("unsupported row count")
    return {
        "n": n,
        "cart_g": 1000 * (12 + seed % 37),
        "dose_g": 25 * (2 + seed % 19),
        "pitch_cm": 5 * (4 + seed % 7),
    }


def direct(params):
    n = params["n"]
    cart_g = params["cart_g"]
    dose_g = params["dose_g"]
    pitch_cm = params["pitch_cm"]
    return sum(pitch_cm * (cart_g + dose_g * (left + right + 1 - step))
               for row in range(n)
               for left in range(row + 1)
               for right in range(row + 1)
               for step in range(left + right + 1))


def specialist(params):
    """Sum cart movements and dose movements separately in closed form."""
    n = params["n"]
    pair = n * (n + 1)
    cart_moves = pair * pair // 4
    dose_moves = pair * (n + 2) * (n * (7 * n + 4) - 1) // 60
    return params["pitch_cm"] * (params["cart_g"] * cart_moves
                                 + params["dose_g"] * dose_moves)
