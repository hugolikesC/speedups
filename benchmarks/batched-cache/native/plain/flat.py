"""One C call per list, with ordinary dictionary insertion order."""
from _flat import serve as _serve


def run(evaluate, batches, max_entries):
    if type(max_entries) is not int:
        raise TypeError("max_entries must be a plain integer")
    if max_entries < 1:
        raise ValueError("max_entries must be positive")
    if not callable(evaluate):
        raise TypeError("evaluate must be callable")
    cache = {}

    def serve(batch):
        nonlocal cache
        try:
            cache, out = _serve(evaluate, batch, cache, max_entries)
        except StopIteration as exc:
            raise RuntimeError("evaluate raised StopIteration") from exc
        return out

    yield from map(serve, batches)
