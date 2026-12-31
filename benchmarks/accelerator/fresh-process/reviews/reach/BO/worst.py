"""Version pages with local checklists and a linked migration archive."""


def example(n):
    """Return n archive pages beside at most 1024 successive versions."""
    if not 1 <= n <= 4096:
        raise ValueError("expected 1 to 4096 archive pages")

    versions = min(n, 1024)
    index = versions
    checklist = 2 * versions
    archive = 3 * versions

    # Each version lists local resources before the next release. The last
    # version points readers to the most recent migration note instead.
    pages = tuple(
        (index + i, i + 1 if i + 1 < versions else archive + n - 1)
        for i in range(versions)
    )
    resources = tuple((checklist + i,) for i in range(versions))
    leaves = ((),) * versions

    # The overview links baseline and current checklists. Each later note
    # links up to five preceding notes, newest first.
    overview = tuple(dict.fromkeys((checklist, checklist + versions - 1)))
    notes = (overview,) + tuple(
        tuple(archive + i - step for step in range(1, min(i, 5) + 1))
        for i in range(1, n)
    )
    requests = tuple((i, checklist + i) for i in range(versions))
    return pages + resources + leaves + notes, requests
