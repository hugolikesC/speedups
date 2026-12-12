"""A bounded LRU variant with one request of lookahead inside a batch."""

from collections import OrderedDict


def run(evaluate, batches, max_entries):
    """Return a one-pass iterator of fresh result lists, starting cold."""
    if type(max_entries) is not int or max_entries < 1:
        raise ValueError("max_entries must be a positive integer")

    cache = OrderedDict()
    lookup = cache.get
    touch = cache.move_to_end
    take = cache.popitem
    missing = object()
    free = max_entries

    def serve(batch):
        nonlocal free
        out = []
        pending = None
        for key in batch:
            if pending is not None:
                # A full miss was waiting for exactly this lookahead.
                # The detached oldest entry still counts as one slot.
                pinned = take(False)
                if key == pinned[0] and max_entries > 1:
                    take(False)  # Evict the second oldest instead.
                else:
                    pinned = None  # Evict the oldest before evaluating.

                cache[pending] = value = evaluate(pending)
                out.append(value)
                pending = None
                if pinned is not None:
                    # Service the known hit and restore both keys in MRU order.
                    cache[key] = value = pinned[1]
                    out.append(value)
                    del pinned
                    continue

            value = lookup(key, missing)
            if value is not missing:
                touch(key)
            elif free:
                free -= 1
                cache[key] = value = evaluate(key)
            else:
                pending = key
                continue
            out.append(value)

        # A trailing miss never looks into another batch.
        if pending is not None:
            take(False)
            cache[pending] = value = evaluate(pending)
            out.append(value)
        return out

    # No batch or output list remains in a suspended local frame.
    return map(serve, batches)
