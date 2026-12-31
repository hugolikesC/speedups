"""Model-specific checklists beside a circular reference manual."""


def example(n):
    """Return the directed links and the product-to-checklist questions."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("n must be an integer from 1 through 4096")
    q = min(n, 1024)
    degree = min(n - 1, 4)

    # Reference pages link to the following topics, wrapping to the start.
    manual = tuple(tuple((i + step) % n for step in range(1, degree + 1))
                   for i in range(n))
    # Each product links first to its own guide, then to a reference topic.
    products = tuple((n + q + i, i) for i in range(q))
    guides = tuple((n + 2 * q + i,) for i in range(q))
    checklists = ((),) * q
    requests = tuple((n + i, n + 2 * q + i) for i in range(q))
    return manual + products + guides + checklists, requests
