"""Calculate the cost of gallery coverage in cents.

The crew and its rates stay fixed throughout the run. Each overtime hour
costs three half-hours of base pay and each regular hour costs one fewer.
The roster guarantees that regular is between zero and n, so the whole
run costs exactly 3*n - regular half-hours of crew pay.
"""


def total(params):
    half_hour = params["lead"] + params["aides"] * params["wage"]
    return half_hour * (3 * params["n"] - params["regular"])
