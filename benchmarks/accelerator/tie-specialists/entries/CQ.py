from collections import defaultdict
from operator import itemgetter


TITLE = "Checkpoint groups and elapsed time bands"
IDEA = (
    "Within each checkpoint group, high bits of the elapsed time order whole "
    "bands, so only bands needed for the requested prefix require stable sorting. "
    "A tight pack of walkers in one band can leave most of the sorting work."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    need = n if limit is None else min(limit, n)
    if n < 32:
        if need == 1:
            return (min(rows, key=itemgetter(1, 2)),)
        return tuple(sorted(rows, key=itemgetter(1, 2))[:need])

    # Rows are (bib, checkpoints left, elapsed tenths of a second).
    if n < 256:
        runs = ([], [], [], [])
        for row in rows:
            runs[row[1]].append(row)
    else:
        groups = tuple(defaultdict(list) for _ in range(4))
        # A 100-minute clock fits in 16 bits. Divide that range into
        # roughly one band per 16 to 32 entries, down to one tick.
        shift = max(0, 21 - n.bit_length())
        for row in rows:
            groups[row[1]][row[2] >> shift].append(row)
        runs = (group[band] for group in groups for band in sorted(group))

    elapsed = itemgetter(2)
    result = []
    for run in runs:
        if not run:
            continue
        if need == 1:
            result.append(min(run, key=elapsed))
            break
        run.sort(key=elapsed)
        if len(run) > need:
            result.extend(run[:need])
            break
        result.extend(run)
        need -= len(run)
        if not need:
            break
    return tuple(result)
