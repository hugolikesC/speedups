"""Destination lines read across all source directories, once per inbound link."""


SOURCE = "sum(page[3] * flow[3] for flow in traffic for page in pages if page[0] == flow[1])"


def direct(data):
    traffic = data["traffic"]
    pages = data["pages"]
    return sum(page[3] * flow[3] for flow in traffic for page in pages if page[0] == flow[1])


def specialist(data):
    """Add contributions by document ID, preserving every pair of matching rows."""
    traffic = data["traffic"]
    pages = data["pages"]
    if not traffic or not pages:
        return 0

    if len(traffic) <= len(pages):
        build, scan, key, other_key = traffic, pages, 1, 0
    else:
        build, scan, key, other_key = pages, traffic, 0, 1

    if len(build) == 1:
        target = build[0][key]
        factor = build[0][3]
        if not factor:
            return 0
        subtotal = 0
        for row in scan:
            if row[other_key] == target:
                subtotal += row[3]
        return factor * subtotal

    totals = {}
    lookup = totals.get
    for row in build:
        weight = row[3]
        if weight:
            document = row[key]
            totals[document] = lookup(document, 0) + weight
    if not totals:
        return 0

    result = 0
    for row in scan:
        weight = row[3]
        if weight:
            result += weight * lookup(row[other_key], 0)
    return result
