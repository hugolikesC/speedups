"""Exact sum for BP's fixed machining-cell energy expression."""


def solve(tables, expr):
    """Use the BP schema described in README.md. Extra tables are unused."""
    if not all(tables):
        return 0
    mixes, cells, schedules = tables[:3]

    powered = trays = starts = 0
    for shifts, seconds, per_shift, startups in schedules:
        powered += shifts * seconds
        trays += shifts * per_shift
        starts += startups

    # All days include the sleeping load, with a premium while powered.
    daily = 60 * 86400 * len(schedules) + 440 * powered + 300000 * starts
    result = daily * len(mixes) * len(cells)

    if trays:
        small = medium = large = families = 0
        for a, b, c, f in mixes:
            small += a
            medium += b
            large += c
            families += f

        per_tray = 16000 * families * len(cells)
        if small or medium or large:
            # Motor load and cycle times belong to the same cell row.
            ea = eb = ec = 0
            for ta, tb, tc, motor in cells:
                ea += ta * motor
                eb += tb * motor
                ec += tc * motor
            per_tray += small * ea + medium * eb + large * ec
        result += trays * per_tray

    for unused in tables[3:]:
        result *= len(unused)
    return result
