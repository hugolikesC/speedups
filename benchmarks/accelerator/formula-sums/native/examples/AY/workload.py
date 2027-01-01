"""Estimate millimetres of paper band for bundles of folded book sections.

Print run x contains first + gain*x sections, called signatures. Each bundle
needs a band across its top and bottom with an overlap for sealing. The two
sides add twice the stack height. Each run gets its own partial bundle if
any signatures remain after packing the full bundles.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    width = rng.choice((132, 148, 170, 210))
    overlap = rng.randint(20, 40)
    params = {
        "n": n,
        "first": rng.randint(15, 180),
        "gain": rng.randint(1, 7),
        "size": rng.choice((20, 24, 25, 30, 40)),
        "thick": rng.randint(1, 2),
        "wrap": 2 * width + overlap,
    }
    # Rounding the negative count down and subtracting it charges for
    # a final partial bundle without adding one to an exact multiple.
    source = (
        "sum(2 * thick * (first + gain*x) - wrap * ((-gain*x - first)//size) "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    signatures = params["first"]
    size = params["size"]
    thickness = params["thick"]
    wrap = params["wrap"]
    full_band = wrap + 2 * size * thickness
    length = 0
    for _ in range(params["n"]):
        full, loose = divmod(signatures, size)
        length += full * full_band
        if loose:
            length += wrap + 2 * loose * thickness
        signatures += params["gain"]
    return length
