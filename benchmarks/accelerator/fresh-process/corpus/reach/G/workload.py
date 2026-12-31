"""Prepare a directed audit of navigation back to a documentation entry page."""

EDGE_LIMIT = 49_152
REQUEST_LIMIT = 1_024


def _priority(path):
    name = path.rsplit("/", 1)[-1]
    if name == "README.md":
        rank = 0
    elif name.casefold() == "readme.md":
        rank = 1
    elif name.casefold() == "index.md":
        rank = 2
    else:
        rank = 3
    return path.count("/"), rank


def _trim(source, links, limit):
    targets = dict.fromkeys(links)
    targets.pop(source, None)
    row = tuple(targets)
    if len(row) <= limit:
        return row
    # Preserve both opening and closing navigation links in supplied order.
    tail = limit // 2
    return row[:limit - tail] + row[len(row) - tail:]


def _graph(docs):
    graph = tuple(doc[2] for doc in docs)
    if sum(map(len, graph)) <= EDGE_LIMIT:
        return graph

    # Count distinct non-self edges without keeping a second dense graph.
    degrees = tuple(len(set(row) - {i}) for i, row in enumerate(graph))
    remaining = EDGE_LIMIT
    limits = [0] * len(graph)
    # Short lists release their unused allowance to the longer ones.
    for i, source in enumerate(sorted(range(len(graph)), key=degrees.__getitem__)):
        limits[source] = min(degrees[source], remaining // (len(graph) - i))
        remaining -= limits[source]
    return tuple(_trim(i, row, limits[i]) for i, row in enumerate(graph))


def build(docs):
    """Return adjacency tuples and source-to-entry-page requests."""
    target = min(range(len(docs)), key=lambda i: _priority(docs[i][0]))
    sources = tuple(i for i in range(len(docs)) if i != target) or (target,)
    size = len(sources)
    if size <= REQUEST_LIMIT:
        return _graph(docs), tuple((i, target) for i in sources)

    def longest(block):
        start = block * size // REQUEST_LIMIT
        stop = (block + 1) * size // REQUEST_LIMIT
        return max(sources[start:stop], key=lambda i: len(docs[i][1]))

    requests = tuple((longest(i), target) for i in range(REQUEST_LIMIT))
    return _graph(docs), requests
