"""Exact group statistics for the five paint inspection tables."""


def solve(tables, edges, group):
    batches, panels, shades, gloss, samples = tables
    if not all(tables):
        return ()

    # Use the shorter reading table to bound the number of panel records.
    # Each slot has the count and weight sum for each of the two sides.
    if len(gloss) <= len(shades):
        first, second, a, b = gloss, shades, 2, 1
    else:
        first, second, a, b = shades, gloss, 1, 2

    readings = {}
    panel_get = readings.get
    for row in first:
        key = row[a]
        slot = panel_get(key)
        if slot is None:
            readings[key] = [1, row[0], 0, 0]
        else:
            slot[0] += 1
            slot[1] += row[0]
    for row in second:
        slot = panel_get(row[b])
        if slot is not None:
            slot[2] += 1
            slot[3] += row[0]

    # Wet samples determine which batches can contribute. Reuse their
    # slots for the aggregate of all qualifying panels in each batch.
    inspection = {}
    batch_get = inspection.get
    for weight, _, _, batch in samples:
        slot = batch_get(batch)
        if slot is None:
            inspection[batch] = [1, weight, 0, 0]
        else:
            slot[0] += 1
            slot[1] += weight
    for weight, _, batch, panel in panels:
        sides = panel_get(panel)
        if sides is None or not sides[2]:
            continue
        slot = batch_get(batch)
        if slot is not None:
            c1, w1, c2, w2 = sides
            slot[2] += c1 * c2
            slot[3] += weight * w1 * w2

    booths = {}
    for weight, batch, _, booth in batches:
        slot = batch_get(batch)
        if slot is None or not slot[2]:
            continue
        samples_n, samples_w, panels_n, panels_w = slot
        count, total = booths.get(booth, (0, 0))
        booths[booth] = count + samples_n * panels_n, total + weight * samples_w * panels_w
    return tuple((label, *booths[label]) for label in sorted(booths))
