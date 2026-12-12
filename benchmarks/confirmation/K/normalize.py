"""Post-study adapter that excludes container overrides from repeat detection."""
if __package__:
    from .candidate import run as _run
else:
    from candidate import run as _run


def run(fn, items, key=None):
    """Map over a finite stable list, including a list with custom equality.

    Members and keys still need to satisfy the pure batch contract. A subclass
    defines the input order through iteration. Keep its original item objects
    but do comparisons and slicing on an ordinary list.
    """
    if type(items) is not list:
        items = [item for item in items]
    return _run(fn, items, key)
