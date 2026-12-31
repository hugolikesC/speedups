"""Exact production-line counts and mass totals for the AS bakery schema."""


def _recipe_totals(recipe_lines, blend_lines, allocations, lots):
    lot_totals = {}
    for mass, _, lot, _ in lots:
        pair = lot_totals.get(lot)
        if pair is None:
            lot_totals[lot] = [1, mass]
        else:
            pair[0] += 1
            pair[1] += mass

    kits = {}
    for packets, lot, kit, _ in allocations:
        source = lot_totals.get(lot)
        if source is None:
            continue
        count, mass = source
        pair = kits.get(kit)
        if pair is None:
            kits[kit] = [count, packets * mass]
        else:
            pair[0] += count
            pair[1] += packets * mass
    del lot_totals
    if not kits:
        return {}

    blends = {}
    for units, blend, _, kit in blend_lines:
        source = kits.get(kit)
        if source is None:
            continue
        count, mass = source
        pair = blends.get(blend)
        if pair is None:
            blends[blend] = [count, units * mass]
        else:
            pair[0] += count
            pair[1] += units * mass
    del kits
    if not blends:
        return {}

    recipes = {}
    for portions, blend, recipe, _ in recipe_lines:
        source = blends.get(blend)
        if source is None:
            continue
        count, mass = source
        pair = recipes.get(recipe)
        if pair is None:
            recipes[recipe] = [count, portions * mass]
        else:
            pair[0] += count
            pair[1] += portions * mass
    return recipes


def solve(tables, edges, group):
    """Use AS's fixed edges and label column. No key or weight restrictions."""
    if not all(tables):
        return ()
    postings, trays, recipe_lines, blend_lines, allocations, lots = tables
    recipes = _recipe_totals(recipe_lines, blend_lines, allocations, lots)
    if not recipes:
        return ()

    formats = {}
    for scale, _, _, capacity in trays:
        pair = formats.get(capacity)
        if pair is None:
            formats[capacity] = [1, scale]
        else:
            pair[0] += 1
            pair[1] += scale

    lines = {}
    get_line = lines.get
    if 4 * len(recipes) * len(formats) <= len(postings):
        # Bound the number of combined summaries by a quarter of the ledger.
        products = {
            cap: {r: (rc * tc, rw * tw) for r, (rc, rw) in recipes.items()}
            for cap, (tc, tw) in formats.items()
        }
        lookup = products.get
        missing = {}
        for runs, recipe, line, capacity in postings:
            source = lookup(capacity, missing).get(recipe)
            if source is None:
                continue
            count, mass = source
            pair = get_line(line)
            if pair is None:
                lines[line] = [count, runs * mass]
            else:
                pair[0] += count
                pair[1] += runs * mass
    else:
        get_recipe = recipes.get
        get_format = formats.get
        for runs, recipe, line, capacity in postings:
            r = get_recipe(recipe)
            if r is None:
                continue
            t = get_format(capacity)
            if t is None:
                continue
            count = r[0] * t[0]
            total = runs * r[1] * t[1]
            pair = get_line(line)
            if pair is None:
                lines[line] = [count, total]
            else:
                pair[0] += count
                pair[1] += total
    return tuple((line, *lines[line]) for line in sorted(lines))
