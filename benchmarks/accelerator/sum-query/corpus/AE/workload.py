"""Do successive documentation links continue or reverse a page size change?"""


SOURCE = "sum((first[3] - first[2]) * (second[3] - second[2]) for first in lengths for second in lengths2 if first[1] == second[0])"


def direct(data):
    lengths = data["lengths"]
    lengths2 = data["lengths2"]
    return sum(
        (first[3] - first[2]) * (second[3] - second[2])
        for first in lengths
        for second in lengths2 if first[1] == second[0]
    )


def specialist(data):
    first, second = data["lengths"], data["lengths2"]
    if not first or not second:
        return 0

    # The middle page is a destination on the first link and a source on the next.
    if len(first) <= len(second):
        small, large, build_key, probe_key = first, second, 1, 0
    else:
        small, large, build_key, probe_key = second, first, 0, 1

    changes = {}
    lookup = changes.get
    for row in small:
        middle = row[build_key]
        changes[middle] = lookup(middle, 0) + (row[3] - row[2])

    total = 0
    for row in large:
        combined = lookup(row[probe_key])
        if combined:
            total += combined * (row[3] - row[2])
    return total
