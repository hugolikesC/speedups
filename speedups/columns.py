"""Stable order by zero-based tuple columns, computed keys, or both.

A column is a plain nonnegative integer. Each requested column must exist on
every row, and rows must be exact tuples if either source is a column. Key
functions follow the pure, total single-type contract of speedups.order.
Only accessed rows, keys and columns can be checked.
"""

__all__ = ("rank_columns", "rank_columns_bundled")


def _key(source):
    if type(source) is int:
        if source < 0:
            raise ValueError("field index must be nonnegative")

        def field(row):
            if type(row) is not tuple:
                raise TypeError("field projection requires a plain tuple row")
            return row[source]

        return field
    if not callable(source):
        raise TypeError("expected a key function or a plain int field index")
    return source


def _direct_columns(rows, primary, secondary, limit):
    from .order import _direct
    return _direct(rows, _key(primary), _key(secondary), limit)


def rank_columns(rows, primary, secondary, limit=None):
    """Return original rows in stable ascending order using portable Python.

    A tie at the last place includes all contenders for that place. Callbacks
    may run in any order or be skipped. A zero limit evaluates no keys.
    """
    from .order import rank_once
    return rank_once(rows, _key(primary), _key(secondary), limit)


def _bundled_strategy(rows, primary, secondary, limit):
    """Choose by request size using only the arguments supplied by the caller."""
    if (type(rows) is tuple and len(rows) >= 256
            and (limit is None or (type(limit) is int and limit > len(rows) // 4))):
        # For a long answer, group by primary value and order ties as needed.
        # This path uses the same exact-tuple contract as field projection.
        from operator import itemgetter
        from .order import rank_bundled

        def getter(source):
            if type(source) is int:
                if source < 0:
                    raise ValueError("field index must be nonnegative")
                return itemgetter(source)
            return source

        return rank_bundled(rows, getter(primary), getter(secondary), limit)
    return rank_columns_bundled(rows, primary, secondary, limit)


def rank_columns_bundled(rows, primary, secondary, limit=None):
    """Use the optional compiled engine for stable prefix or full ordering."""
    try:
        from ._frontier import rank
    except ModuleNotFoundError as exc:
        if exc.name != __package__ + "._frontier":
            raise
        raise ImportError("install the matching native speedups-lab wheel or use rank_columns") from exc
    return rank(rows, primary, secondary, limit)
