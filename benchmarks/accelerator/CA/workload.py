"""Estimate stock labels for hand-thrown cups and bowls before firing."""

from bisect import bisect_right
from functools import cache
from random import Random


# Nominal fill volumes printed on the studio's stock labels, in millilitres.
_LABELS = (0, 60, 90, 120, 150, 180, 200, 240, 300, 350, 400, 450, 500, 600,
           750, 900, 1000, 1250, 1500, 2000, 2500, 3000, 4000)
_DENOMINATOR = 42_000_000_000_000

# Internal rim diameter, base diameter and depth of sample forms in mm.
_FORMS = ((65, 43, 55), (74, 51, 72), (84, 58, 90), (94, 67, 98),
          (108, 73, 88), (128, 77, 63), (148, 94, 78), (177, 96, 86),
          (196, 113, 92), (215, 125, 107))


def label():
    return "Pottery stock by expected fill volume"


def _geometry(shape):
    rim = shape >> 16
    base = (shape >> 8) & 255
    depth = shape & 255
    return depth * (rim * rim + rim * base + base * base)


def score(item):
    """Predicted brim capacity in whole ml, using a truncated cone and pi = 22/7."""
    retained = 1000 - (item & 255)
    return (_geometry(item >> 8) * 11 * retained ** 3) // _DENOMINATOR


def post(value):
    """Leave ten percent headroom and round down to a stocked label."""
    return _LABELS[bisect_right(_LABELS, 9 * value // 10) - 1]


def special(payload):
    _, frames = payload
    # Pull the label thresholds back through both integer divisions.
    cuts = tuple(((10 * v + 8) // 9) * _DENOMINATOR for v in _LABELS[1:])
    factors = tuple(11 * (1000 - r) ** 3 for r in range(256))
    geometry = cache(_geometry)

    def classify(item):
        numerator = geometry(item >> 8) * factors[item & 255]
        return _LABELS[bisect_right(cuts, numerator)]

    lookup = cache(classify)
    output = []
    hits = dry = skip = 0
    for _, items in frames:
        if skip:
            output.append(tuple(map(classify, items)))
            skip -= 1
            continue
        output.append(tuple(map(lookup, items)))
        # When few whole records repeat, retain geometry reuse and
        # periodically retry the full lookup in case the mix changes.
        new_hits = lookup.cache_info().hits
        dry = dry + 1 if 16 * (new_hits - hits) < len(items) else 0
        hits = new_hits
        if dry == 2:
            dry, skip = 0, 3
    return tuple(output)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def piece(form, spread):
        rim, base, depth = form
        rim += pick(2 * spread + 1) - spread
        base += pick(2 * spread + 1) - spread
        depth += pick(2 * spread + 1) - spread
        return (rim << 16) | (base << 8) | depth

    def studio():
        # Four current clay lots. Each has a pair of designs with small
        # variations in the measured dimensions of individual vessels.
        designs = [(_FORMS[pick(5)], _FORMS[5 + pick(5)]) for _ in range(4)]
        lots = [[piece(pair[pick(2)], 3) for _ in range(46 + pick(13))]
                for pair in designs]
        shrink = [90 + pick(51) for _ in lots]
        frames = []
        for t in range(24):
            if t:
                # A revised test tile changes one whole lot. The inventory
                # can also gain a piece or lose a rejected one.
                j = pick(4)
                drift = 1 + pick(8)
                if shrink[j] < 75 or (shrink[j] < 160 and pick(2)):
                    shrink[j] += drift
                else:
                    shrink[j] -= drift
                action = pick(4)
                if action == 0:
                    lots[j].append(piece(designs[j][pick(2)], 3))
                elif action == 1:
                    lots[j].pop(pick(len(lots[j])))
            items = tuple((shape << 8) | rate
                          for lot, rate in zip(lots, shrink) for shape in lot)
            frames.append(((), items))
        return (), tuple(frames)

    def kiln_trials():
        # A mixed load shares a clay body. Compare four close firing
        # estimates for every piece before moving on to the next load.
        frames = []
        for _ in range(6):
            load = [piece(_FORMS[pick(len(_FORMS))], 8) for _ in range(164 + pick(89))]
            rate = 75 + pick(61)
            for trial in range(4):
                if trial:
                    rate += 2 + pick(6)
                items = tuple((shape << 8) | rate for shape in load)
                frames.append(((), items))
        return (), tuple(frames)

    return {"ordinary": studio(), "adverse": kiln_trials()}
