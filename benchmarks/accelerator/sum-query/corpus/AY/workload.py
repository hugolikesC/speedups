"""Count source-line visits in an audit that rescans a file for each link."""


SOURCE = "sum(page[3] * stats[2] for page in pages for stats in counts if stats[0] == page[0])"


def direct(data):
    pages = data["pages"]
    counts = data["counts"]
    return sum(
        page[3] * stats[2]
        for page in pages
        for stats in counts if stats[0] == page[0]
    )


def specialist(data):
    pages = data["pages"]
    counts = data["counts"]
    if not pages or not counts:
        return 0

    if len(counts) <= len(pages):
        indexed, stored, scanned, weight = counts, 2, pages, 3
    else:
        indexed, stored, scanned, weight = pages, 3, counts, 2

    totals = {row[0]: row[stored] for row in indexed}
    lookup = totals.get
    if len(totals) != len(indexed):
        # A duplicate key overwrote a value. Restore every row's contribution.
        totals.clear()
        for row in indexed:
            doc = row[0]
            totals[doc] = lookup(doc, 0) + row[stored]

    visits = 0
    for row in scanned:
        visits += row[weight] * lookup(row[0], 0)
    return visits
