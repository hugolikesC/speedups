"""Count three-exhibit trails including the positions of both signs."""


SOURCE = "sum((clips + hooks * (middle - first)) * (clips + hooks * (last - middle)) for last in range(n) for middle in range(last) for first in range(middle))"


def generate(seed, n):
    """Choose a uniform rail and plinth layout for a one-way gallery."""
    layout = abs(seed)
    return {"n": n, "hooks": 1 + layout % 4, "clips": (layout // 4) % 3}


def direct(params):
    n = params["n"]
    hooks = params["hooks"]
    clips = params["clips"]
    return sum((clips + hooks * (middle - first)) * (clips + hooks * (last - middle))
               for last in range(n) for middle in range(last) for first in range(middle))


def specialist(params):
    n = params["n"]
    if n < 3:
        return 0
    hooks = params["hooks"]
    clips = params["clips"]
    # Two wall signs, one wall sign or none contribute multiples of
    # C(n+2, 5), C(n+1, 4) and C(n, 3). Factor out n*(n-1)*(n-2)/120.
    rail = hooks * (n + 1)
    choices = rail * (rail + hooks + 10 * clips) + 20 * clips * clips
    return n * (n - 1) * (n - 2) * choices // 120
