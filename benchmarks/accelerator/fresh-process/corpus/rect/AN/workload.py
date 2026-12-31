"""Build path-local documentation reports by file size and outgoing links."""


def build(docs):
    """Use each input file once, retaining its position in relative path order."""
    highest = (1 << 31) - 1
    cuts = (0, 1, 512, 1024, 2048, 4096, 8192, 16384, highest)
    bands = tuple(zip(cuts, cuts[1:]))
    rows = []
    folders = {}
    for i, (path, content, outlinks) in enumerate(docs):
        # Reserve the largest key for the exclusive end of the last band.
        rows.append((min(len(content), highest - 1), min(len(outlinks), highest)))
        # All descendants of a directory are contiguous in path order.
        folder = path.rpartition("/")[0]
        while folder:
            first = folders.get(folder, (i, i))[0]
            folders[folder] = first, i + 1
            folder = folder.rpartition("/")[0]

    # Reserve full coverage before selecting any additional directory reports.
    n = len(rows)
    scopes = {(0, n): None}
    for start in range(0, n, 50):
        scopes[start, min(n, start + 50)] = None

    limit = 1024 // len(bands)
    ranked = sorted(folders.values(), key=lambda span: (span[0] - span[1], span[0]))
    for left, right in ranked:
        if len(scopes) >= limit or right - left < 2:
            break
        scopes[left, right] = None

    requests = tuple(
        (left, right, lo, hi)
        for left, right in scopes
        for lo, hi in bands
    )
    return tuple(rows), requests
