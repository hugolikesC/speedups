from itertools import islice
from operator import itemgetter


TITLE = "Buffered cutoff for practice sessions"
IDEA = (
    "Compare session codes first and inspect missed beats only on a matching "
    "cutoff code when deciding which later takes to keep. Stable sorting trims "
    "the buffer when it doubles, which happens often on descending input."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if limit is None or limit >= len(rows):
        ordered = sorted(rows, key=itemgetter(4))
        ordered.sort(key=itemgetter(0))
        return tuple(ordered)

    pair = itemgetter(0, 4)
    capacity = 2 * limit
    stream = iter(rows)
    best = sorted(islice(stream, capacity), key=pair)
    del best[limit:]
    session, missed = pair(best[-1])

    for row in stream:
        # The retained prefix already beats any worse or later equal take.
        if row[0] > session:
            continue
        if row[0] == session and row[4] >= missed:
            continue
        best.append(row)
        if len(best) == capacity:
            best.sort(key=pair)
            del best[limit:]
            session, missed = pair(best[-1])

    if len(best) > limit:
        best.sort(key=pair)
        del best[limit:]
    return tuple(best)
