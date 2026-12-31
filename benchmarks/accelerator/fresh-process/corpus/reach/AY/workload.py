"""Build reverse-link audits for moves of documentation entry pages."""

from bisect import bisect_left


EDGE_LIMIT = 49_152
REQUEST_LIMIT = 1_024


def _rounds(streams, limit):
    """Take one item per active stream before taking its next item."""
    active = tuple(streams)
    while active:
        pending = []
        for stream in active:
            item = next(stream, None)
            if item is not None:
                yield item
                limit -= 1
                if not limit:
                    return
                pending.append(stream)
        active = pending


def _backlinks(page, outlinks):
    seen = {page}
    for dest in outlinks:
        if dest not in seen:
            seen.add(dest)
            yield dest, page


def _audit(source, path, landing, pages):
    # Check the closest ancestor overview first.
    directory = path.rpartition("/")[0]
    parent = None
    while directory:
        directory = directory.rpartition("/")[0]
        parent = landing.get(directory)
        if parent is not None:
            yield source, parent
            break

    # Merge the two sides of the path-sorted page list by index distance.
    right = bisect_left(pages, source)
    left = right - 1
    if right < len(pages) and pages[right] == source:
        right += 1
    while left >= 0 or right < len(pages):
        if right == len(pages) or (left >= 0 and source - pages[left] <= pages[right] - source):
            target = pages[left]
            left -= 1
        else:
            target = pages[right]
            right += 1
        if target != parent:
            yield source, target


def build(docs):
    graph = [[] for _ in docs]
    linking = set()
    edges = (_backlinks(i, record[2]) for i, record in enumerate(docs))
    for dest, page in _rounds(edges, EDGE_LIMIT):
        graph[dest].append(page)
        linking.add(page)

    readmes = []
    indexes = []
    landing = {}
    pages = []
    for i, (path, content, _) in enumerate(docs):
        directory, _, name = path.rpartition("/")
        stem = name.rsplit(".", 1)[0].casefold()
        if directory and stem == "readme":
            readmes.append(i)
        if directory and stem == "index":
            indexes.append(i)
        if i not in linking:
            continue
        if stem in ("readme", "index"):
            if stem == "readme" or directory not in landing:
                landing[directory] = i
            pages.append(i)
        elif content.lstrip().startswith((b"# ", b"#\t")):
            pages.append(i)

    if not pages:
        pages = sorted(linking)
    sources = readmes or indexes
    if len(sources) > REQUEST_LIMIT:
        last = len(sources) - 1
        sources = [sources[i * last // (REQUEST_LIMIT - 1)] for i in range(REQUEST_LIMIT)]
    streams = (_audit(i, docs[i][0], landing, pages) for i in sources)
    return tuple(map(tuple, graph)), tuple(_rounds(streams, REQUEST_LIMIT))
