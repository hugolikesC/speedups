"""Distinct outbound Markdown targets per file, grouped by folder."""


def build(docs):
    direct = {}
    for source, (path, _, links) in enumerate(docs):
        folder = tuple(path.split("/")[:-1])
        targets = set(links)
        targets.discard(source)
        direct.setdefault(folder, []).append(len(targets))

    # Sorting component tuples puts a folder's own files first, followed by
    # its descendants. Names like "guide-2" cannot split the "guide" subtree.
    values = []
    folders = {(0, len(docs))}
    pages = []
    previous = ()
    starts = []
    for folder in sorted(direct):
        left = len(values)
        shared = 0
        for a, b in zip(previous, folder):
            if a != b:
                break
            shared += 1

        # Close completed subtrees and open any new ancestors, even those
        # that have no Markdown files immediately inside them.
        while len(starts) > shared:
            folders.add((starts.pop(), left))
        starts.extend([left] * (len(folder) - shared))
        previous = folder

        values.extend(direct[folder])
        right = len(values)
        folders.add((left, right))
        if right - left > 32:
            pages.extend((i, min(i + 32, right)) for i in range(left, right, 32))

    for left in starts:
        folders.add((left, len(values)))

    requests = sorted(folders, key=lambda span: (span[0] - span[1], span[0]))
    requests.extend(pages)
    return tuple(values), tuple(requests[:1024])
