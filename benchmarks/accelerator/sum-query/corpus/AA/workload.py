"""Count target lines reviewed once per incoming link."""

SOURCE = "sum(page[3] * degree[3] for page in pages for degree in counts if degree[0] == page[0])"


def direct(data):
    pages = data["pages"]
    counts = data["counts"]
    return sum(
        page[3] * degree[3]
        for page in pages
        for degree in counts if degree[0] == page[0]
    )


def specialist(data):
    indexed = data["pages"]
    scanned = data["counts"]
    if len(indexed) > len(scanned):
        indexed, scanned = scanned, indexed
    if not indexed:
        return 0

    # Both tables put the document ID first and the relevant measure last.
    weights = {row[0]: row[3] for row in indexed}
    lookup = weights.get
    if len(weights) != len(indexed):
        # Repeated IDs require all matching contributions.
        weights.clear()
        for row in indexed:
            key = row[0]
            weights[key] = lookup(key, 0) + row[3]

    total = 0
    for row in scanned:
        value = row[3]
        if value:
            total += value * lookup(row[0], 0)
    return total
