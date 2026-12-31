"""Exact station totals for the five-table bike service schema."""

from collections import defaultdict


def _pair():
    return [0, 0]


def _stock(products, lots):
    """Summarize product and lot choices by the ticket's fitting code."""
    fits = defaultdict(_pair)
    if len(products) <= len(lots):
        # Each unique SKU can route its lots straight to the fitting bucket.
        # The dictionary length detects even identical duplicate products.
        targets = {sku: (fits[fit], w) for w, fit, sku, _ in products}
        if len(targets) == len(products):
            find = targets.get
            for w, _, sku, _ in lots:
                hit = find(sku)
                if hit is not None:
                    bucket, preference = hit
                    bucket[0] += 1
                    bucket[1] += preference * w
            return {fit: pair for fit, pair in fits.items() if pair[0]}
        del targets

    # A repeated SKU can serve several fittings. Reduce all its lots once,
    # then apply that summary once per physical catalogue row.
    stock = defaultdict(_pair)
    for w, _, sku, _ in lots:
        bucket = stock[sku]
        bucket[0] += 1
        bucket[1] += w
    find = stock.get
    for w, fit, sku, _ in products:
        hit = find(sku)
        if hit is not None:
            bucket = fits[fit]
            bucket[0] += hit[0]
            bucket[1] += w * hit[1]
    return {fit: pair for fit, pair in fits.items() if pair[0]}


def solve(tables, edges, group):
    if edges != ((0, 2, 1), (0, 3, 1), (1, 2, 2), (2, 2, 2)) or group != 1:
        raise ValueError("Expected the bike service schema")
    tickets, pads, oils, pad_lots, oil_lots = tables
    if not all(tables):
        return ()
    brakes = _stock(pads, pad_lots)
    if not brakes:
        return ()
    grades = _stock(oils, oil_lots)
    if not grades:
        return ()

    stations = defaultdict(_pair)
    brake_for = brakes.get
    oil_for = grades.get
    for weight, station, brake, grade in tickets:
        pad = brake_for(brake)
        if pad is None:
            continue
        oil = oil_for(grade)
        if oil is None:
            continue
        bucket = stations[station]
        bucket[0] += pad[0] * oil[0]
        bucket[1] += pad[1] * oil[1] * weight
    return tuple((s, c, w) for s, (c, w) in sorted(stations.items()))
