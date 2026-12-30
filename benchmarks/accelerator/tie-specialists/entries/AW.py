from itertools import chain, islice
from operator import itemgetter


TITLE = "Shared route buckets for the earliest release"
IDEA = (
    "Normalize each printed route code once in the earliest release and append "
    "stops to shared route buckets in input order. A wider prefix needs another "
    "pass and a time sort, with later route lookups confined to ties in the prefix."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)
    take = len(rows) if limit is None else min(limit, len(rows))
    release = itemgetter(0)
    earliest = min(map(release, rows))

    # Distinct printed labels may name the same route. Merge as rows arrive.
    routes = {}
    aliases = {}
    lookup = aliases.get
    for row in rows:
        if row[0] == earliest:
            label = row[1]
            append = lookup(label)
            if append is None:
                append = routes.setdefault(secondary(row), []).append
                aliases[label] = append
            append(row)

    if take == 1:
        return (routes[min(routes)][0],)
    groups = map(routes.__getitem__, sorted(routes))
    head = tuple(islice(chain.from_iterable(groups), take))
    if len(head) == take:
        return head

    # Sort later releases by time first. Resolve only ties reaching the prefix.
    need = take - len(head)
    rest = [row for row in rows if row[0] != earliest]
    rest.sort(key=release)
    names = {}

    def route(row):
        key = names.get(row[1])
        if key is None:
            key = names[row[1]] = secondary(row)
        return key

    size = len(rest)
    i = 0
    while i < need:
        j = i + 1
        stamp = rest[i][0]
        while j < size and rest[j][0] == stamp:
            j += 1
        if j > i + 1:
            rest[i:j] = sorted(rest[i:j], key=route)
        i = j
    return head + tuple(rest[:need])
