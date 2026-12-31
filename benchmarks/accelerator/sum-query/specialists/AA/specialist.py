"""Exact total of the fixed trail drainage trip comprehension."""


def _totals(rows):
    a = b = c = d = 0
    for x, y, z, w in rows:
        a += x
        b += y
        c += z
        d += w
    return a, b, c, d


def solve(data):
    jobs = data["jobs"]
    crews = data["crews"]
    kits = data["kits"]
    if not jobs or not crews or not kits:
        return 0

    distance, ascent, drains, road = _totals(jobs)
    distance *= 2
    wages = walking = climbing = 0
    for pace, uphill, lead, assistant in crews:
        rate = lead + assistant
        wages += rate
        walking += rate * pace
        climbing += rate * uphill

    # Walking, climbing and the road charge recur for every kit.
    trip = len(kits) * (distance * walking + ascent * climbing + len(crews) * road)
    if not wages and not drains:
        return trip

    handling, clearing, carrying, supplies = _totals(kits)
    minutes = len(jobs) * handling + drains * clearing + distance * carrying
    return trip + wages * minutes + len(crews) * drains * supplies
