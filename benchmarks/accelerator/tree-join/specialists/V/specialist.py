"""Single-call bundle totals for the fixed BD paint promotion joins."""

from collections import defaultdict


def _pair():
    return [0, 0]


def _inventory(rows, key):
    totals = defaultdict(_pair)
    for row in rows:
        pair = totals[row[key]]
        pair[0] += 1
        pair[1] += row[0]
    return totals


def _extend(rows, lookup, output, inventory):
    """Attach one physical row to each matching bundle and regroup."""
    totals = defaultdict(_pair)
    if inventory:
        find = inventory.get
        for row in rows:
            choices = find(row[lookup])
            if choices is not None:
                pair = totals[row[output]]
                pair[0] += choices[0]
                pair[1] += row[0] * choices[1]
    return totals


def _roller_families(frames, sleeves, trays):
    # A sleeve and tray are interchangeable as the first side of this join.
    # Build only the smaller inventory and fold the other side straight in.
    if len(sleeves) <= len(trays):
        fittings = _extend(trays, 3, 3, _inventory(sleeves, 1))
    else:
        fittings = _extend(sleeves, 1, 1, _inventory(trays, 3))
    return _extend(frames, 2, 3, fittings)


def solve(tables, edges, group):
    """Use BD's fixed edge columns and group by the offer district."""
    if not all(tables):
        return ()
    offers, shades, frames, tins, sleeves, trays = tables
    families = _roller_families(frames, sleeves, trays)
    if not families:
        return ()
    cards = _extend(shades, 3, 1, _inventory(tins, 2))
    if not cards:
        return ()

    paint_for = cards.get
    roller_for = families.get
    districts = defaultdict(_pair)
    for placements, district, card, family in offers:
        paint = paint_for(card)
        if paint is None:
            continue
        roller = roller_for(family)
        if roller is None:
            continue
        result = districts[district]
        result[0] += paint[0] * roller[0]
        result[1] += placements * paint[1] * roller[1]
    return tuple((label, *districts[label]) for label in sorted(districts))
