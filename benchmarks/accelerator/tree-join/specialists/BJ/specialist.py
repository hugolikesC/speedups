"""Exact fan assembly statistics for the fixed BY join tree."""


def _lots(rows):
    totals = {}
    for weight, key, _, _ in rows:
        count, total = totals.get(key, (0, 0))
        totals[key] = count + 1, total + weight
    return totals


def solve(tables, edges, group):
    """Group by ticket line using the fixed housing, motor and coating links."""
    if not all(tables):
        return ()
    tickets, housings, motors, coatings, gaskets, leads = tables

    # Each model stores its housing pair and the completed model pair.
    models = {}
    rims = _lots(gaskets)
    for weight, model, rim, _ in housings:
        gasket = rims.get(rim)
        if gasket is None:
            continue
        part = models.get(model)
        if part is None:
            models[model] = [gasket[0], weight * gasket[1], 0, 0]
        else:
            part[0] += gasket[0]
            part[1] += weight * gasket[1]
    del rims
    if not models:
        return ()

    # Combine each motor and its leads directly with the full housing subtotal.
    plugs = _lots(leads)
    for weight, _, model, plug in motors:
        part = models.get(model)
        if part is None:
            continue
        lead = plugs.get(plug)
        if lead is not None:
            part[2] += part[0] * lead[0]
            part[3] += part[1] * (weight * lead[1])
    del plugs

    finishes = _lots(coatings)
    lines = {}
    for units, line, model, finish in tickets:
        coat = finishes.get(finish)
        if coat is None:
            continue
        part = models.get(model)
        if part is None or not part[2]:
            continue
        count = part[2] * coat[0]
        total = units * part[3] * coat[1]
        stats = lines.get(line)
        if stats is None:
            lines[line] = [count, total]
        else:
            stats[0] += count
            stats[1] += total

    return tuple((line, *lines[line]) for line in sorted(lines))
