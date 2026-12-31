"""Exact dry mass for the fixed panel, backing, adhesive and tape query."""

from bisect import bisect_left


def solve(data):
    panels = data["panels"]
    rolls = data["rolls"]
    glues = data["glues"]
    tapes = data["tapes"]
    if not panels or not rolls or not glues or not tapes:
        return 0

    family = {}
    glue_for = family.get
    for _, surface, wet, loss in glues:
        count, dry = glue_for(surface, (0, 0))
        family[surface] = count + 1, dry + wet - loss

    # Each bucket holds two roll coefficients and two panel coefficients.
    buckets = {}
    lookup = buckets.get
    for width, density, surface, _ in rolls:
        matched = glue_for(surface)
        if matched is None:
            continue
        count, dry = matched
        bucket = lookup(width)
        if bucket is None:
            buckets[width] = [count, density * count + dry, 0, 0]
        else:
            bucket[0] += count
            bucket[1] += density * count + dry
    if not buckets:
        return 0
    del glue_for, family

    palette = {}
    tape_for = palette.get
    for colour, lap, linear, _ in tapes:
        count, twice, overlap = tape_for(colour, (0, 0, 0))
        palette[colour] = count + 1, twice + 2 * linear, overlap + linear * lap

    # Freeze the physical widths before adding aliases for gaps. Every
    # threshold in a gap selects the same suffix of physical widths.
    widths = sorted(buckets)
    widest = widths[-1]
    for width, length, colour, grams in panels:
        if width > widest:
            continue
        matched = tape_for(colour)
        if matched is None:
            continue
        bucket = lookup(width)
        if bucket is None:
            bucket = buckets[widths[bisect_left(widths, width)]]
            buckets[width] = bucket
        count, twice, overlap = matched
        bucket[2] += grams * 1000 * count + (width + length) * twice + overlap
        bucket[3] += width * length * count

    # Include the current roll width before charging panels tied with it.
    choices = density_sum = total = 0
    for width in reversed(widths):
        n, mass, base, area = buckets[width]
        choices += n
        density_sum += mass
        total += base * choices + area * density_sum
    return total
