"""Directed navigation between nearby pages in a documentation tree."""


_EDGE_LIMIT = 49_152
_PAIR_LIMIT = 512


def _graph(docs):
    links = tuple(row[2] for row in docs)
    if sum(map(len, links)) <= _EDGE_LIMIT:
        return links

    # Keep one new destination per active page per pass. Each iterator
    # advances only forward, even through runs of repeated links.
    rows = [{} for _ in docs]
    active = [(i, iter(row)) for i, row in enumerate(links) if row]
    remaining = _EDGE_LIMIT
    while active and remaining:
        continuing = []
        for source, targets in active:
            row = rows[source]
            for target in targets:
                if target != source and target not in row:
                    row[target] = None
                    continuing.append((source, targets))
                    remaining -= 1
                    break
            if not remaining:
                break
        active = continuing
    return tuple(tuple(row) for row in rows)


def _sample(pairs, slots):
    """Take the midpoint of each equal portion in discovery order."""
    if not slots:
        return []
    if len(pairs) <= slots:
        return pairs
    return [pairs[(2 * i + 1) * len(pairs) // (2 * slots)] for i in range(slots)]


def _requests(docs):
    last_in_folder = {}
    last_report = {}
    local, parallel, boundaries = [], [], []
    previous = None
    for i, (path, body, _) in enumerate(docs):
        if not body or body.isspace():
            continue
        folder, slash, name = path.rpartition("/")
        sibling = last_in_folder.get(folder)
        if sibling is not None:
            local.append((sibling, i))
        last_in_folder[folder] = i

        peer = None
        if slash:
            key = (folder.rpartition("/")[0], name)
            peer = last_report.get(key)
            if peer is not None and peer != sibling:
                parallel.append((peer, i))
            last_report[key] = i

        if previous is not None and previous not in (sibling, peer):
            boundaries.append((previous, i))
        previous = i

    # Split the budget evenly when possible, sharing unused capacity.
    local_limit = max(_PAIR_LIMIT // 2, _PAIR_LIMIT - len(parallel))
    pairs = _sample(local, local_limit)
    pairs.extend(_sample(parallel, _PAIR_LIMIT - len(pairs)))
    pairs.extend(_sample(boundaries, _PAIR_LIMIT - len(pairs)))
    return tuple(request for a, b in pairs for request in ((a, b), (b, a)))


def build(docs):
    """Return a link graph and navigation requests in both directions."""
    return _graph(docs), _requests(docs)
