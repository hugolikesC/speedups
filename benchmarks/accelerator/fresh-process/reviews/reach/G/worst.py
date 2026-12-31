"""Audit links to section summaries in a paginated manual."""


def example(n):
    """Return a catalog, section summaries and n pages with reading links."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 4096:
        raise ValueError("n must be between 1 and 4096")

    sections = (n + 4) // 5
    first = 1 + sections
    catalog = tuple(range(1, first))
    summaries = ((),) * sections

    # Each page links to its summary and previews up to three later pages.
    pages = tuple(
        (1 + i // 5,) + tuple(range(first + i + 1, first + min(n, i + 4)))
        for i in range(n)
    )
    graph = (catalog,) + summaries + pages
    requests = ((0, 1),) + tuple(
        (first + 5 * i, 1 + i) for i in range(sections)
    )
    return graph, requests
