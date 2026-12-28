"""Select map layer styles at integer hundredths of a zoom level."""

from bisect import bisect_right
from collections import defaultdict
from random import Random


def label():
    return ("Preview a map through four animated changes of zoom",
            "Proof atlas sheets at unrelated scales with imported style rules")


def _layers(draw, fine):
    layers = []
    for _ in range(48):
        rules = []
        stop = 100
        for _ in range(4 + draw(4)):
            stop += 150 + (draw(201) if fine else 50 * draw(5))
            rules.append((stop, 1 + draw(64)))
        layers.append(tuple(rules))
    return tuple(layers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    local = _layers(draw, False)
    home = 750 + draw(251)
    current = home
    preview = [home]
    # Two zoom steps, a small adjustment and a return to the saved view.
    for goal in (home + 100, home + 200, home + 120 + draw(51), home):
        for frame in range(1, 16):
            # Cubic easing, rounded to the nearest hundredth of a level.
            weight = frame * frame * (45 - 2 * frame)
            preview.append(current + ((goal - current) * weight + 1687) // 3375)
        current = goal

    imported = _layers(draw, True)
    sheets = tuple(350 + draw(1551) for _ in range(60))
    return {"ordinary": ("next", local, tuple(preview)),
            "adverse": ("next", imported, sheets)}


def special(payload):
    """Compile the style vector for each possible zoom band once per call."""
    kind, layers, zooms = payload
    if kind != "next":
        raise ValueError(kind)

    # At each exclusive limit, replace that layer's rule with its successor.
    changes = defaultdict(list)
    active = []
    for index, rules in enumerate(layers):
        active.append(rules[0] if rules else None)
        for rule, successor in zip(rules, rules[1:] + (None,)):
            changes[rule[0]].append((index, successor))

    limits = sorted(changes)
    bands = [tuple(active)]
    for limit in limits:
        # Apply ties in input order before saving the next vector.
        for index, successor in changes[limit]:
            active[index] = successor
        bands.append(tuple(active))

    return tuple(bands[bisect_right(limits, zoom)] for zoom in zooms)
