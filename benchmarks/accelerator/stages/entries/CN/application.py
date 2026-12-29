"""Classify text box anchors in an eleven-inch page layout."""


def label():
    return "Page header, body and footer bands for text boxes"


def make(seed, n, k):
    if n == 0:
        return ()
    start = (7919 * seed) % 79200
    records = []
    for i in range(n):
        # A layout can reuse the same height on different pages or columns.
        top = (start + 1201 * (i % k)) % 79200
        page, box = divmod(i, 32)
        records.append(f"{top:05d} D{seed} P{page + 1} B{box + 1}")
    return tuple(records)


def prepare(item):
    """Read the distance from the page top in hundredths of a point."""
    return int(item[:5])


def finish(value):
    """The first and last half inch are reserved for running matter."""
    if value < 3600:
        return "header"
    if value < 75600:
        return "body"
    return "footer"


def fast(items):
    # A bare five-digit lower bound sorts before any record starting with it.
    return tuple([
        "header" if row < "03600" else "body" if row < "75600" else "footer"
        for row in items
    ])
