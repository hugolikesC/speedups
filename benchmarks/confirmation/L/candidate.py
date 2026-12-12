from itertools import islice
from operator import itemgetter
from time import perf_counter_ns as clock


def _direct(fn, rest, head, n):
    out = [fn(x) for x in rest]
    out[:0] = head
    return out, n


def run(fn, items, key=None):
    """Return ordered shareable answers and the actual number of calls."""
    n = len(items)
    if n < 16:
        return [fn(x) for x in items], n
    rest = iter(items)
    start = clock()
    head = [fn(next(rest))]
    cost = clock() - start
    if n < 100 and cost < 500:
        return _direct(fn, rest, head, n)
    sample = n >= 100 and cost < 800

    index = {}
    keys = items if key is None else map(key, items)
    lookup = map(index.setdefault, keys, range(n))
    refs = []
    width = 16
    while len(refs) < n:
        if sample:
            start = clock()
            head.extend([fn(x) for x in islice(rest, 12)])
            cost = (clock() - start) // 12
            if cost < (235 if key is None else 135):
                return _direct(fn, rest, head, n)
        count = min(width, n - len(refs))
        end = len(refs) + count
        start = clock()
        refs.extend(lookup if end == n else islice(lookup, count))
        elapsed = clock() - start
        if len(refs) != end:
            raise RuntimeError("incomplete key traversal")
        unique = len(index)
        if end == 16 and key is None and unique <= 8 and n % unique == 0:
            kind = type(items[0])
            if type(items) is list and (kind is bytes or kind is str or kind is int):
                if all(type(x) is kind for x in items) and items[:unique] * (n // unique) == items:
                    head.extend([fn(x) for x in items[len(head):unique]])
                    return head[:unique] * (n // unique), len(head)
        if unique == n or elapsed > cost * count + 1200:
            return _direct(fn, rest, head, n)
        if 8 * unique >= 7 * end and 3 * elapsed > cost * count + 3000:
            return _direct(fn, rest, head, n)
        sample = unique == end and len(head) == 1
        width = 64 if width == 16 else 1024

    m = len(head)
    paid = 1 if m == 1 else len(set(refs[:m]))
    slots = [None] * n
    slots[:m] = head
    for i in islice(index.values(), paid, None):
        slots[i] = fn(items[i])
    return list(itemgetter(*refs)(slots)), m + len(index) - paid
