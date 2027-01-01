"""Adjust a ski slope's grooming fuel budget in millilitres.

The crew works parallel lanes across a tapered slope, starting at a tree
line. Lane x is gain metres longer than its predecessor. A lane whose
centre is within the sheltered strip, including its edge, saves fuel on
packed snow. Beyond the edge, drifting snow adds fuel per metre. The
result is the signed change from the budget for ordinary snow.
"""

from random import Random


_SOURCE = (
    "sum((base + gain*x) * extra if width * (2*x + 1) > 2*edge "
    "else -saving * (base + gain*x) for x in range(n))"
)


def generate(seed, n, h):
    """Use metres for lengths and millilitres per metre for both rates."""
    rng = Random(seed)
    width = rng.randint(4, 6)
    span = n * width
    return _SOURCE, {
        "n": n,
        "width": width,
        "edge": rng.randint((span + 2) // 3, 2 * span // 3),
        "base": rng.randint(180, 650),
        "gain": rng.randint(1, 5),
        "extra": rng.randint(3, 8),
        "saving": rng.randint(1, 3),
    }


def direct(params):
    length = params["base"]
    gain = params["gain"]
    width = params["width"]
    edge = params["edge"]
    extra = params["extra"]
    saving = params["saving"]
    total = 0
    left = 0
    for _ in range(params["n"]):
        right = left + width
        if edge - left >= right - edge:
            total -= length * saving
        else:
            total += length * extra
        left = right
        length += gain
    return total
