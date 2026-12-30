from heapq import nsmallest
from operator import itemgetter


TITLE = "Stable paint panel ranking with a distance suffix"
IDEA = (
    "Squaring the three magnitude digits removes the signs, and one character "
    "after a separator encodes the distance for a stable string sort. "
    "A small prefix can prune colours beyond the cutoff, but this extra pass "
    "saves little if most panels share one colour."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    size = len(rows)
    if size < 2:
        return tuple(rows)

    squares = {str(i): i * i for i in range(10)}

    def packed(row):
        # Signed one-digit offsets occupy three fixed fields.
        reading = row[2]
        distance = squares[reading[1]] + squares[reading[4]] + squares[reading[7]]
        # NUL precedes every printable code character, even for prefix ties.
        return f"{row[0]}\0{chr(distance)}"

    if limit is not None and limit <= size // 8:
        # Include the entire boundary colour before comparing distances.
        cutoff = nsmallest(limit, map(itemgetter(0), rows))[-1]
        candidates = (row for row in rows if row[0] <= cutoff)
        return tuple(nsmallest(limit, candidates, key=packed))

    ordered = sorted(rows, key=packed)
    if limit is not None and limit < size:
        return tuple(ordered[:limit])
    return tuple(ordered)
