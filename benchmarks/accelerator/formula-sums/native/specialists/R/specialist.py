"""Compute the signed fuel adjustment for uniformly spaced grooming lanes."""


def total(params) -> int:
    """Sum two arithmetic progressions in constant space and time.

    For one-based lane j, shelter includes the centre exactly when
    2 * width * j <= 2 * edge + width. Positive width and an edge within
    the slope keep the sheltered count between zero and n.

    For the first t lanes, twice the distance is t * (2*base - gain + t*gain).
    Charge the exposed rate everywhere, then replace it with the negative
    saving on the sheltered prefix. This assumes a constant gain in length
    and a fixed rate per metre on each side of the edge.
    """
    n = params["n"]
    if n == 0:
        return 0
    width = params["width"]
    k = (2 * params["edge"] + width) // (2 * width)
    gain = params["gain"]
    linear = 2 * params["base"] - gain
    extra = params["extra"]

    twice_all = n * (linear + n * gain)
    twice_sheltered = k * (linear + k * gain)
    return (extra * twice_all - (extra + params["saving"]) * twice_sheltered) // 2
