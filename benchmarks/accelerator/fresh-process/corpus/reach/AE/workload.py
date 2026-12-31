"""Audit paths from Markdown pages to indexes of their enclosing folders."""


def _distinct(source, links):
    seen = {source}
    for target in links:
        if target not in seen:
            seen.add(target)
            yield target


def _graph(docs):
    links = tuple(record[2] for record in docs)
    remaining = 49_152
    if sum(map(len, links)) <= remaining:
        return links

    # Give each source one more distinct destination per round until full.
    rows = [[] for _ in docs]
    active = [(i, _distinct(i, row)) for i, row in enumerate(links) if row]
    while active and remaining:
        again = []
        for source, stream in active:
            target = next(stream, None)
            if target is not None:
                rows[source].append(target)
                remaining -= 1
                if not remaining:
                    break
                again.append((source, stream))
        active = again
    return tuple(map(tuple, rows))


def _pairs(folders, indexes):
    for source, folder in enumerate(folders):
        while True:
            for target in indexes.get(folder, ()):
                if target != source:
                    yield source, target
            if not folder:
                break
            folder = folder.rpartition("/")[0]


def build(docs):
    """Keep corpus IDs and request reachability in the supplied link direction."""
    folders = []
    indexes = {}
    names = ("readme", "index", "_index", "summary", "contents", "toc")
    for i, (path, content, _) in enumerate(docs):
        folder, _, filename = path.rpartition("/")
        folders.append(folder)
        stem = filename.rsplit(".", 1)[0]
        if not stem or not content or content.isspace():
            continue
        if stem.casefold() in names:
            indexes.setdefault(folder, []).append(i)
        else:
            # A sibling page such as guide.md may introduce the guide/ folder.
            subfolder = folder + "/" + stem if folder else stem
            indexes.setdefault(subfolder, []).append(i)

    # Sample the middle of each equal interval across the full ordered stream.
    count = sum(1 for _ in _pairs(folders, indexes))
    pairs = _pairs(folders, indexes)
    if count <= 1024:
        requests = tuple(pairs)
    else:
        keep = {(2 * i + 1) * count // 2048 for i in range(1024)}
        requests = tuple(pair for i, pair in enumerate(pairs) if i in keep)
    return _graph(docs), requests
