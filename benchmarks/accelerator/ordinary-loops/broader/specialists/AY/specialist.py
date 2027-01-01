"""Find the largest combined stock in individual units.

For nearby integer product codes, subtract the smallest code to index a
list of totals. The list never needs more slots than there are bin entries.
Short sheets and sparse catalogues use a dictionary instead.
"""


def _compact(codes, packs, units_per_pack):
    first = min(codes)
    width = max(codes) - first + 1
    if width > len(codes):
        return None

    units = [0] * width
    for code, count, size in zip(codes, packs, units_per_pack, strict=True):
        units[code - first] += count * size

    largest = max(units)
    if largest == 0:
        # A gap could hide a negative maximum on a sheet of adjustments.
        return max(units[code - first] for code in codes)
    return largest


def total(codes, packs, units_per_pack):
    if type(codes) is list and type(packs) is list and type(units_per_pack) is list:
        n = len(codes)
        if n < 2 and n == len(packs) == len(units_per_pack):
            return packs[0] * units_per_pack[0] if n else 0
        if n >= 16 and type(codes[0]) is int:
            try:
                largest = _compact(codes, packs, units_per_pack)
            except TypeError:
                # Mixed code types may support dictionary keys only.
                pass
            else:
                if largest is not None:
                    return largest

    totals = {}
    previous = totals.get
    for code, count, size in zip(codes, packs, units_per_pack, strict=True):
        totals[code] = previous(code, 0) + count * size
    return max(totals.values(), default=0)
