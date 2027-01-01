"""Count all starting positions of a status marker, including overlaps.

For a short ASCII marker, translate each sample to a byte whose bit j
indicates a match with character j of the marker. In little-endian order,
advancing one sample and one marker position advances nine bits. A match
is a run of set bits at this stride as long as the marker.

We reserve at least one zero bit in every byte. A run starting at a
nonzero bit offset would encounter that gap before reaching full length.
Each surviving bit therefore counts exactly one complete occurrence.
"""


def total(log, marker):
    width = len(marker)
    if width <= 1:
        return log.count(marker)
    if width >= len(log):
        return int(log == marker)

    # If the first character never repeats, occurrences cannot overlap.
    if marker.find(marker[0], 1) < 0:
        return log.count(marker)

    if width > 7 or not log.isascii() or not marker.isascii():
        hits = 0
        pos = log.find(marker)
        while pos >= 0:
            hits += 1
            pos = log.find(marker, pos + 1)
        return hits

    codes = bytearray(256)
    for j, status in enumerate(marker.encode("ascii")):
        codes[status] |= 1 << j
    flags = int.from_bytes(log.encode("ascii").translate(codes), "little")

    # Combine two matching runs, overlapping them on the last step as needed.
    span = 1
    while span < width and flags:
        shift = min(span, width - span)
        flags &= flags >> (9 * shift)
        span += shift
    return flags.bit_count()
