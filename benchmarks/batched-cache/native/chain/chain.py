"""Thin lazy driver for the optional _chain CPython extension."""
from sys import maxsize

from _chain import _make


def run(evaluate, batches, max_entries):
    """Yield one fresh answer list per batch with scratch LRU boundaries."""
    if type(max_entries) is not int:
        raise TypeError("max_entries must be a plain integer")
    if max_entries < 1:
        raise ValueError("max_entries must be positive")
    if not callable(evaluate):
        raise TypeError("evaluate must be callable")
    # No object collection can exceed the interpreter's addressable length.
    serve = _make(evaluate, min(max_entries, maxsize))

    def guarded(batch):
        try:
            return serve(batch)
        except StopIteration as exc:
            raise RuntimeError("evaluate raised StopIteration") from exc

    # No input or output list local survives in the suspended generator.
    # In particular an evaluator may return its exact string key.
    yield from map(guarded, batches)
