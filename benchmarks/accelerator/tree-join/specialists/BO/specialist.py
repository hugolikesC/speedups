"""Grouped count and weight products for the weekly menu schema."""


def _rollup(rows, child, link, label):
    """Attach a keyed subtotal, then group the resulting contributions."""
    groups = {}
    current = None
    find = child.get
    for row in rows:
        pair = find(row[link])
        if pair is None:
            continue

        key = row[label]
        if key != current:
            if current is not None:
                groups[current] = (count, total)
            # The same key may recur after arbitrarily many other groups.
            count, total = groups.get(key, (0, 0))
            current = key
        count += pair[0]
        total += row[0] * pair[1]

    if current is not None:
        groups[current] = (count, total)
    return groups


def solve(tables, edges, group):
    """Return ordered weekly statistics for any rows on the CI join tree."""
    if group != 3 or edges != ((0, 2, 3), (1, 1, 2), (0, 2, 1), (2, 1, 2)):
        raise ValueError("expected the weekly menu schema")
    menu, lines, offers, servings, slots = tables
    if not (menu and lines and offers and servings and slots):
        return ()

    options = {}
    for weight, _, vendor, _ in slots:
        count, total = options.get(vendor, (0, 0))
        options[vendor] = (count + 1, total + weight)

    options = _rollup(offers, options, 1, 2)  # vendor to ingredient
    if not options:
        return ()
    options = _rollup(lines, options, 1, 3)   # ingredient to recipe
    if not options:
        return ()
    # Both menu branches use the same recipe key. Each serving extends
    # every matching line choice without consulting the menu again.
    options = _rollup(servings, options, 1, 1)
    if not options:
        return ()
    weeks = _rollup(menu, options, 2, 3)
    return tuple((week, count, total) for week, (count, total) in sorted(weeks.items()))
