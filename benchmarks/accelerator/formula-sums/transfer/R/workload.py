"""Measure how much of a cut acrylic pattern fits a slotted display frame.

The two templates number their rectangular pieces and slots from zero.
At position x the insert is base + x**2 micrometres wide. The frame
allows opening + taper * x micrometres after assembly clearance. Length
and thickness always fit. Inserts cannot move to a different slot.

Each successive insert is one millimetre longer. Multiplying the width
in micrometres by length and thickness in millimetres gives volume in
thousandths of a cubic millimetre. Count only inserts that fit untrimmed.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    base = rng.randint(2000, 5000)
    # The frame uses a straight taper. Its slope follows the chord of
    # the curved width pattern from the first piece to a design station
    # partway along the row. A further small allowance widens every slot.
    percent = rng.randint(57, 74)
    hundreds, rest = divmod(max(0, n - 1), 100)
    station = hundreds * percent + rest * percent // 100
    params = {
        "n": n,
        "base": base,
        "opening": base + rng.randint(0, 24),
        "taper": station,
        "length": rng.randint(16, 40),
        "thickness": rng.randint(2, 4),
    }
    source = (
        "sum(((thickness * (length + x)) * (base + x**2)) for x in range(n) "
        "if ((base + x**2) <= (opening + (taper * x))))"
    )
    return source, params


def direct(params):
    n = params["n"]
    base = params["base"]
    opening = params["opening"]
    taper = params["taper"]
    length = params["length"]
    thickness = params["thickness"]
    total = 0
    for x in range(n):
        width = base + x * x
        if width <= opening + taper * x:
            total += thickness * (length + x) * width
    return total
