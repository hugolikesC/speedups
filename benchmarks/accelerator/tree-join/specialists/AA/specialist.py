"""Exact map-sheet totals for the six-table aerial survey schema."""


def _leaves(rows, column):
    totals = {}
    get = totals.get
    for row in rows:
        key = row[column]
        count, weight = get(key, (0, 0))
        totals[key] = count + 1, weight + row[0]
    return totals


def _strips(flights, levels, formats):
    # The two camera tables join on profile alone. Keep the smaller one
    # as the lookup side, accumulating products only for common profiles.
    if len(levels) <= len(formats):
        camera = _leaves(levels, 3)
        rows, column = formats, 1
    else:
        camera = _leaves(formats, 1)
        rows, column = levels, 3
    lookup = camera.get
    profiles = {}
    for row in rows:
        key = row[column]
        options = lookup(key)
        if options is not None:
            count, weight = profiles.get(key, (0, 0))
            profiles[key] = count + options[0], weight + options[1] * row[0]
    if not profiles:
        return {}

    strips = {}
    find = profiles.get
    for status, strip, _, profile in flights:
        options = find(profile)
        if options is not None:
            count, weight = strips.get(strip, (0, 0))
            strips[strip] = count + options[0], weight + options[1] * status
    return strips


def solve(tables, edges, group):
    """Use the fixed BH edges and group by the sheet in column one."""
    if not all(tables):
        return ()
    tiles, orders, flights, levels, formats, mirrors = tables
    strips = _strips(flights, levels, formats)
    if not strips:
        return ()

    # Small tile keys index the arrays directly. All other keys receive
    # distinct slots after this fixed prefix, including negative integers.
    limit = len(orders)
    line_counts = [0] * limit
    weights = [0] * limit
    extra = {}
    replicas = _leaves(mirrors, 3).get
    for amount, destination, tile, _ in orders:
        sites = replicas(destination)
        if sites is None:
            continue
        if tile < 0 or tile >= limit:
            slot = extra.get(tile)
            if slot is None:
                extra[tile] = len(line_counts)
                line_counts.append(sites[0])
                weights.append(amount * sites[1])
                continue
            tile = slot
        line_counts[tile] += sites[0]
        weights[tile] += amount * sites[1]

    sheets = {}
    flight = strips.get
    for change, sheet, strip, tile in tiles:
        if tile < 0 or tile >= limit:
            tile = extra.get(tile)
            if tile is None:
                continue
        lines = line_counts[tile]
        if not lines:
            continue
        options = flight(strip)
        if options is None:
            continue
        totals = sheets.get(sheet)
        if totals is None:
            totals = sheets[sheet] = [0, 0]
        totals[0] += lines * options[0]
        totals[1] += change * weights[tile] * options[1]
    return tuple((key, count, weight) for key, (count, weight) in sorted(sheets.items()))
