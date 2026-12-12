"""Matched direct and built-in LRU controls with one C call per row."""

from functools import lru_cache
from sys import maxsize

from _invoke import serve as _serve


def _validate(evaluate, max_entries):
    if type(max_entries) is not int:
        raise TypeError("max_entries must be a plain integer")
    if max_entries < 1:
        raise ValueError("max_entries must be positive")
    if not callable(evaluate):
        raise TypeError("evaluate must be callable")


def _driver(fn):
    def serve(batch):
        try:
            return _serve(fn, batch)
        except StopIteration as exc:
            # Otherwise the outer map could silently end the stream.
            raise RuntimeError("evaluate raised StopIteration") from exc

    return serve


def run(evaluate, batches, max_entries):
    """Create one cold functools LRU per stream. Evict immediately on misses."""
    _validate(evaluate, max_entries)
    cached = lru_cache(maxsize=min(max_entries, maxsize))(evaluate)
    yield from map(_driver(cached), batches)


def direct(evaluate, batches, max_entries):
    """Evaluate every position. Validate capacity for interface parity."""
    _validate(evaluate, max_entries)
    yield from map(_driver(evaluate), batches)
