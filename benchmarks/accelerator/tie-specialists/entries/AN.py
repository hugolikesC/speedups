from operator import itemgetter


TITLE = "Ticket sort with receipt line lookup on ties"
IDEA = "Only tied tickets need receipt line comparisons, and identical scan records share one JSON decode. If every ticket matches and every record differs, a full ranking needs two sorts and a lookup table as large as the batch."


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    decoded = {}

    def line(row):
        record = row[2]
        number = decoded.get(record)
        if number is None:
            number = decoded[record] = secondary(row)
        return number

    if limit == 1:
        source = iter(rows)
        best = next(source)
        for row in source:
            if row[0] < best[0] or (row[0] == best[0] and row[2] != best[2]
                                    and line(row) < line(best)):
                best = row
        return (best,)

    ordered = sorted(rows, key=itemgetter(0))
    n = len(ordered)
    take = n if limit is None else min(n, limit)
    ticket = ordered[0][0]
    resolved = 0
    # Include the first excluded row to detect a tie across the cutoff.
    for i in range(1, min(n, take + 1)):
        row = ordered[i]
        if row[0] != ticket:
            ticket = row[0]
            continue
        if i < resolved:
            continue
        if i + 1 == n or ordered[i + 1][0] != ticket:
            first = ordered[i - 1]
            if row[2] != first[2] and line(row) < line(first):
                ordered[i - 1], ordered[i] = row, first
        else:
            resolved = i + 2
            while resolved < n and ordered[resolved][0] == ticket:
                resolved += 1
            group = ordered[i - 1:resolved]
            group.sort(key=line)
            ordered[i - 1:resolved] = group
            if resolved >= take:
                break
    return tuple(ordered) if take == n else tuple(ordered[:take])
