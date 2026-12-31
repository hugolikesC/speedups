"""Check whether archived manual pages link forward to their replacements."""


def example(n):
    """An index links to current pages first, then to a circular archive."""
    if not 1 <= n <= 4096:
        raise ValueError("expected 1 to 4096 archived pages")
    count = min(n, 512)
    current = tuple(range(n, n + count))
    index = n + count
    archive = tuple(((i + 1) % n,) for i in range(n))
    graph = archive + ((),) * count + (current + (0,),)
    requests = tuple(
        (source, target)
        for i, target in enumerate(current)
        for source in (index, i * n // count)
    )
    return graph, requests
