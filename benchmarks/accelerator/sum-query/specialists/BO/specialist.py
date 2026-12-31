"""Exact aggregate allowance for kitchen cabinet hardware and fitting quotes."""

from bisect import bisect_left, bisect_right


def _suffixes(thresholds, bins):
    """A row in bin i meets thresholds 0 through i, including both ends."""
    result = {}
    count = x = y = z = 0
    for i in range(len(thresholds) - 1, -1, -1):
        n, a, b, c = bins[i]
        count += n
        x += a
        y += b
        z += c
        if count:
            result[thresholds[i]] = count, x, y, z
    return result


def _orders_by_system(orders, slides):
    # A mounting system can occur at several lengths. Keep both keys until
    # the depth comparison has been applied.
    offers = {}
    lookup = offers.get
    for length, system, price, minutes in slides:
        key = system, length
        cell = lookup(key)
        if cell is None:
            offers[key] = [1, price, minutes]
        else:
            cell[0] += 1
            cell[1] += price
            cell[2] += minutes

    lengths = sorted({length for _, length in offers})
    shortest = lengths[0]
    bins = [[0, 0, 0, 0] for _ in lengths]
    routes = {}
    route = routes.get
    for quantity, depth, levels, allowance in orders:
        if depth <= shortest:
            continue
        cell = route(depth)
        if cell is None:
            # The last strictly shorter slide is just before the left cut.
            cell = routes[depth] = bins[bisect_left(lengths, depth) - 1]
        cell[0] += 1
        cell[1] += quantity
        cell[2] += quantity * levels
        cell[3] += quantity * allowance

    orders_for = _suffixes(lengths, bins)
    systems = {}
    for (system, length), (copies, prices, times) in offers.items():
        eligible = orders_for.get(length)
        if eligible is None:
            continue
        count, units, pieces, budget = eligible
        cell = systems.get(system)
        if cell is None:
            systems[system] = cell = [0, 0, 0, 0, 0]
        cell[0] += count * copies
        cell[1] += units * copies
        cell[2] += pieces * copies
        cell[3] += pieces * times
        cell[4] += budget * copies - pieces * prices
    return systems


def _fitters_by_requirement(fitters, requirements):
    grades = sorted(requirements)
    minimum = grades[0]
    bins = [[0, 0, 0, 0] for _ in grades]
    routes = {}
    route = routes.get
    for skill, rate, alignment, trip in fitters:
        if skill < minimum:
            continue
        cell = route(skill)
        if cell is None:
            # An exactly qualified fitter belongs on the eligible side.
            cell = routes[skill] = bins[bisect_right(grades, skill) - 1]
        cell[0] += 1
        cell[1] += rate
        cell[2] += alignment * rate
        cell[3] += trip
    return _suffixes(grades, bins)


def solve(data):
    """Sum the fixed four-table cabinet comprehension using integer arithmetic."""
    orders = data["orders"]
    slides = data["slides"]
    drawers = data["drawers"]
    fitters = data["fitters"]
    if not orders or not slides or not drawers or not fitters:
        return 0
    systems = _orders_by_system(orders, slides)
    if not systems:
        return 0

    boxes = {}
    lookup = boxes.get
    for system, price, minutes, required in drawers:
        if system not in systems:
            continue
        key = system, required
        cell = lookup(key)
        if cell is None:
            boxes[key] = [1, price, minutes]
        else:
            cell[0] += 1
            cell[1] += price
            cell[2] += minutes
    if not boxes:
        return 0

    staff = _fitters_by_requirement(fitters, {grade for _, grade in boxes})
    total = 0
    for (system, grade), (copies, prices, times) in boxes.items():
        eligible = staff.get(grade)
        if eligible is None:
            continue
        teams, rates, adjustment, travel = eligible
        pairs, units, pieces, mounting, balance = systems[system]
        # Only the box price and assembly minutes vary inside this group.
        shared = balance * teams - mounting * rates - units * adjustment - pairs * travel
        total += copies * shared - pieces * (prices * teams + times * rates)
    return total
