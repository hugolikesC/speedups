"""Batch scratch with exact least-recently-used survivors."""

from itertools import islice


def run(evaluate, batches, max_entries):
    """Evaluate each distinct ID missing at the start of a batch once."""
    cache = {}
    newest_first = False
    missing = object()
    limit = max_entries

    def serve(requests):
        nonlocal cache, newest_first
        n = len(requests)
        if not n:
            return []

        # Loan the old table to this batch. No entry is evicted during service.
        work = cache
        if n <= 2 * limit:
            # Moving hits to the end is cheap for short lists.
            if newest_first:
                cache = work = dict(reversed(work.items()))
                newest_first = False
            if n == len(work) and requests == list(work):
                # Visiting every slot from oldest to newest preserves the order.
                return list(work.values())

            out = []
            for key in requests:
                value = work.pop(key, missing)
                if value is missing:
                    value = evaluate(key)
                work[key] = value
                out.append(value)
            excess = len(work) - limit
            if excess > 0:
                for key in list(islice(work, excess)):
                    del work[key]
            return out

        # On a long hot batch a single lookup per ID may suffice. No calls to
        # evaluate occur in this trial, including when the last ID is a miss.
        out = None
        if requests[0] in work:
            try:
                out = [work[key] for key in requests]
            except KeyError:
                pass
        if out is None:
            out = [work[key] if key in work else work.setdefault(key, evaluate(key))
                   for key in requests]

        # The first appearances in reverse order are the last uses. Repeated
        # assignment to an existing dict entry leaves its position unchanged.
        recent = {}
        target = min(limit, len(work))
        for key in reversed(requests):
            recent[key] = work[key]
            if len(recent) == target:
                break
        else:
            # Every ID added in this batch is already present. Only untouched
            # old IDs can acquire new positions, in decreasing recency order.
            recent.update(work if newest_first else reversed(work.items()))
            while len(recent) > limit:
                recent.popitem()

        cache = recent
        newest_first = True
        return out

    # A returning function drops all scratch before the caller receives a row.
    return map(serve, batches)
