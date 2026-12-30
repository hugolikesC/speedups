from collections import defaultdict
from itertools import chain, islice


TITLE = "Skip rental count comparisons after finding an unused pack"
IDEA = (
    "Past rentals are nonnegative, so once the leading pack is unused only "
    "an earlier pickup can beat it. Larger requests drain stable buckets "
    "by pickup time and rental count, which costs extra space when many "
    "distinct pairs occur."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)
    if limit == 1:
        remaining = iter(rows)
        best = next(remaining)
        while True:
            pickup, rentals = best[1], best[2]
            if rentals == 0:
                for row in remaining:
                    if row[1] < pickup:
                        break
                else:
                    return (best,)
            else:
                for row in remaining:
                    minute = row[1]
                    if minute == pickup:
                        if row[2] < rentals:
                            break
                    elif minute < pickup:
                        break
                else:
                    return (best,)
            # The iterator resumes after this strictly better candidate.
            best = row

    times = defaultdict(lambda: defaultdict(list))
    for row in rows:
        times[row[1]][row[2]].append(row)
    groups = (times[minute][count]
              for minute in sorted(times)
              for count in sorted(times[minute]))
    stop = len(rows) if limit is None else min(limit, len(rows))
    return tuple(islice(chain.from_iterable(groups), stop))
