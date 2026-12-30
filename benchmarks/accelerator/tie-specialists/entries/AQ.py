from operator import itemgetter
from string import ascii_uppercase


TITLE = "Section buckets and lazy spine ordering"
IDEA = (
    "Sort only the needed letter sections and decode spine labels within tied shelf marks. "
    "A cart concentrated in one section may still require sorting every mark."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    take = n if limit is None else min(n, limit)
    mark = itemgetter(0)
    decoded = {}

    def spine(row):
        label = row[1]
        value = decoded.get(label)
        if value is None:
            decoded[label] = value = secondary(row)
        return value

    if take == 1:
        lowest = min(map(mark, rows))
        tied = [row for row in rows if row[0] == lowest]
        return (tied[0] if len(tied) == 1 else min(tied, key=spine),)

    if n <= 2 * len(ascii_uppercase):
        ordered = sorted(rows, key=mark)
    else:
        sections = {letter: [] for letter in ascii_uppercase}
        for row in rows:
            sections[row[0][0]].append(row)
        ordered = []
        for books in sections.values():
            if books:
                books.sort(key=mark)
                ordered.extend(books)
                if len(ordered) >= take:
                    break

    # A tied mark can cross the cutoff, but cannot cross a section boundary.
    size = len(ordered)
    i = 0
    while i < take:
        start = i
        first = ordered[i]
        i += 1
        if i == size or ordered[i][0] != first[0]:
            continue
        second = ordered[i]
        i += 1
        if i == size or ordered[i][0] != first[0]:
            if first[1] != second[1] and spine(first) > spine(second):
                ordered[start], ordered[start + 1] = second, first
        else:
            while i < size and ordered[i][0] == first[0]:
                i += 1
            ordered[start:i] = sorted(ordered[start:i], key=spine)
    return tuple(ordered[:take])
