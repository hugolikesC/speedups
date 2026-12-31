"""Break down documentation volume by directory and internal link density."""


def _subtrees(docs):
    # Sorted paths make each directory a contiguous run. Close directories
    # when the next path no longer shares their complete components.
    spans = {(0, len(docs))}
    previous = starts = ()
    for i, (path, _, _) in enumerate(docs):
        folders = tuple(path.split("/")[:-1])
        common = 0
        for old, new in zip(previous, folders):
            if old != new:
                break
            common += 1
        spans.update((start, i) for start in starts[common:])
        starts = starts[:common] + (i,) * (len(folders) - common)
        previous = folders
    spans.update((start, len(docs)) for start in starts)
    return tuple(sorted(spans, key=lambda span: (span[0] - span[1], span[0])))


def build(docs):
    """Return (relative density, bytes) rows and half-open subtree queries."""
    limit = (1 << 31) - 1
    bands = ((0, 1), (1, 50), (50, 200), (200, limit))
    volume = sum(len(body) for _, body, _ in docs)
    counts = tuple(
        len({dest for dest in links if dest != i})
        for i, (_, _, links) in enumerate(docs)
    )
    destinations = sum(counts)

    def density(size, count):
        if not count:
            return 0
        # A positive count implies a nonzero corpus denominator.
        percent = 100 * count * max(1, volume) // (max(1, size) * destinations)
        return min(limit - 1, max(1, percent))

    rows = tuple(
        (density(len(body), count), min(limit, len(body)))
        for (_, body, _), count in zip(docs, counts)
    )
    scopes = _subtrees(docs)[:1024 // len(bands)]
    requests = tuple(
        (left, right, lo, hi)
        for left, right in scopes
        for lo, hi in bands
    )
    return rows, requests
