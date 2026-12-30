from collections import defaultdict
from itertools import chain, islice


TITLE = "Camera model aliases with stable condition buckets"
IDEA = (
    "If mint listings fill the request, only those need model ordering. "
    "In larger sets each raw spelling leads to its normalized model's lists "
    "in arrival order, though a shortage of mint listings costs an extra scan."
)


def _grades():
    return (None, [], [], [], [], [], [])


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)
    need = len(rows) if limit is None else min(limit, len(rows))
    mint_only = False
    if need < len(rows):
        mint = [row for row in rows if row[0] == 1]
        if len(mint) >= need:
            rows = mint
            mint_only = True

    if len(rows) < 64:
        key = secondary if mint_only else lambda row: (row[0], secondary(row))
        if need == 1:
            return (min(rows, key=key),)
        return tuple(sorted(rows, key=key)[:need])

    models = defaultdict(list if mint_only else _grades)
    spellings = {}
    for row in rows:
        name = row[1]
        dest = spellings.get(name)
        if dest is None:
            dest = spellings[name] = models[secondary(row)]
        if mint_only:
            dest.append(row)
        else:
            dest[row[0]].append(row)

    ordered = [models[name] for name in sorted(models)]
    if mint_only:
        groups = ordered
    else:
        groups = (model[grade] for grade in range(1, 7) for model in ordered)
    return tuple(islice(chain.from_iterable(groups), need))
