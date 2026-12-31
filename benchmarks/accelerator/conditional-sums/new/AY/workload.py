"""Packing and collection charges for a lane of orchard plot deliveries."""

from random import Random


SOURCE = (
    "sum(0 if gap_a*x*x + gap_b*x + gap_c == 0 else "
    "(heavy if band_a*x*x + band_b*x + band_c >= 0 else normal) "
    "* (packing + (cart if yard_a*x*x + yard_b*x + yard_c < 0 else truck)) "
    "+ (dispatch + travel*x if gate_a*x*x + gate_b*x + gate_c > 0 else 0) "
    "for x in range(n))"
)


def generate(seed, n):
    draw = Random(seed).randint
    span = max(1, n - 1)
    # Positions and distances are in plot spacings from the lane entrance.
    access = max(1, span * draw(32, 47) // 100)
    first = span * draw(12, 26) // 100
    last = span * draw(58, 69) // 100
    gate = span * draw(72, 88) // 100
    reach = max(1, span * draw(11, 23) // 100)
    offset = reach * draw(20, 65) // 100
    normal = draw(18, 42)
    return {
        "n": n,
        # No cartons at the access aisle.
        "gap_a": 1, "gap_b": -2 * access, "gap_c": access * access,
        # (x - first) * (last - x) includes both end plots.
        "band_a": -1, "band_b": first + last, "band_c": -first * last,
        # The transfer yard is offset from the lane at the access aisle.
        "yard_a": 1, "yard_b": -2 * access,
        "yard_c": access * access + offset * offset - reach * reach,
        "gate_a": 0, "gate_b": 1, "gate_c": -gate,
        "normal": normal, "heavy": normal + draw(12, 35),
        "packing": draw(34, 78), "cart": draw(7, 15), "truck": draw(20, 40),
        "dispatch": draw(200, 400), "travel": draw(1, 3),
    }


def direct(params):
    n = params["n"]
    gap_a, gap_b, gap_c = params["gap_a"], params["gap_b"], params["gap_c"]
    band_a, band_b, band_c = params["band_a"], params["band_b"], params["band_c"]
    yard_a, yard_b, yard_c = params["yard_a"], params["yard_b"], params["yard_c"]
    gate_a, gate_b, gate_c = params["gate_a"], params["gate_b"], params["gate_c"]
    heavy, normal = params["heavy"], params["normal"]
    packing, cart, truck = params["packing"], params["cart"], params["truck"]
    dispatch, travel = params["dispatch"], params["travel"]
    return sum(
        0 if gap_a*x*x + gap_b*x + gap_c == 0 else
        (heavy if band_a*x*x + band_b*x + band_c >= 0 else normal)
        * (packing + (cart if yard_a*x*x + yard_b*x + yard_c < 0 else truck))
        + (dispatch + travel*x if gate_a*x*x + gate_b*x + gate_c > 0 else 0)
        for x in range(n)
    )
