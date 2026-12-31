"""Total squared gap imbalance for three-ticket spot checks."""

SOURCE = "sum((last - 2 * middle + first) * (last - 2 * middle + first) * stride * stride for last in range(n) for middle in range(last) for first in range(middle))"


def generate(seed, n):
    # A roll cut from a numbered sheet receives one column of serials.
    return {"n": n, "stride": 1 + seed % 12}


def direct(params):
    n = params["n"]
    stride = params["stride"]
    return sum(
        (last - 2 * middle + first) * (last - 2 * middle + first) * stride * stride
        for last in range(n)
        for middle in range(last)
        for first in range(middle)
    )


def specialist(params):
    # The sum of squared index imbalances is twice C(n+1, 5).
    # Pair factors equally far from n-1. For n below four a factor is zero.
    centre = params["n"] - 1
    square = centre * centre
    stride = params["stride"]
    return stride * stride * centre * (square - 1) * (square - 4) // 60
