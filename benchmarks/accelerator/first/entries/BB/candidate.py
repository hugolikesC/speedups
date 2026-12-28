"""Direct first pass with bounded promotion on evidence of reuse."""

from heapq import nlargest


class _Results(dict):
    """Only used for batches with evidence of repeated keys."""

    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields

    def __missing__(self, item):
        if self.fields is None:
            raw = self.score(item)
        else:
            raw = self.score(item, self.fields.__getitem__)
        if len(self) >= 256:
            self.clear()
        result = self[item] = self.post(raw)
        return result


class _Inputs(dict):
    """Copy each field into a block's projection on its first read."""

    def __init__(self, fields):
        self.fields = fields

    def __missing__(self, name):
        value = self[name] = self.fields[name]
        return value


def _repair(score, post, fields, changes, items, old, blocks, cutoff):
    # First edited repeat discovers dependencies while producing real values.
    changed = tuple(name for name, _ in changes)
    revised = None
    keep_order = cutoff is not None
    for i, known in enumerate(blocks):
        if known is not None and known.isdisjoint(changed):
            continue
        view = _Inputs(fields)
        start = i * 32
        end = start + 32
        part = tuple(post(score(x, view.__getitem__)) for x in items[start:end])
        blocks[i] = frozenset(view)
        before = old[start:end]
        if part != before:
            if keep_order and (max(before) >= cutoff or max(part) >= cutoff):
                keep_order = False
            if revised is None:
                revised = list(old)
            revised[start:end] = part
    if revised is None:
        return old, True
    return tuple(revised), keep_order


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = range(len(values))
    if 32 * k < len(values):
        return tuple(nlargest(k, order, key=values.__getitem__))
    return tuple(sorted(order, key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 12:
        changes, items = frames[0]
        if fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        return (_rank(values, k) if k else values,)

    results = []
    previous = prior = blocks = cache = None
    copies = 1
    for changes, items in frames:
        if changes:
            if len(changes) == 1:
                name, value = changes[0]
                if fields[name] == value:
                    changes = ()
                else:
                    fields[name] = value
            else:
                fields.update(changes)
        n = len(items)
        same = items == previous
        if same and not changes:
            results.append(results[-1])
            continue
        if k and items[0] == items[-1] and items.count(items[0]) == n:
            results.append(tuple(range(k)))
            previous = prior = blocks = cache = None
            continue

        if same and cache is None and copies == 1 and n >= 8 and len(frames) > 2:
            if blocks is None:
                blocks = [None] * ((n + 31) // 32)
            cutoff = prior[results[-1][-1]] if k and n > 32 else None
            values, keep = _repair(score, post, fields, changes, items, prior, blocks, cutoff)
            if keep:
                prior = values
                results.append(results[-1])
                continue
        else:
            blocks = None
            if changes:
                cache = None
            keys = items
            copies = 1
            if n >= 12:
                # Probe a short prefix. Multiplication requires a full check.
                prefix = items[:16]
                if len(set(prefix)) * 4 <= len(prefix) * 3:
                    if n <= 2048 and prefix[0] in prefix[1:]:
                        period = prefix.index(prefix[0], 1)
                        if not n % period and prefix[:period] * (n // period) == items:
                            keys, copies = prefix[:period], n // period
                    if copies == 1 and cache is None:
                        cache = _Results(score, post, fields)
                elif cache is not None:
                    if items[0] not in cache and items[1] not in cache:
                        cache = None
                elif previous and not changes:
                    # Pay to index the previous prefix only after overlap.
                    sample = previous[:256]
                    if items[0] in sample and items[1] in sample:
                        cache = _Results(score, post, fields)
                        cache.update(zip(sample, prior))
            if cache is not None:
                values = tuple(map(cache.__getitem__, keys))
            elif fields is None:
                values = tuple(map(post, map(score, keys)))
            else:
                values = tuple(post(score(x, fields.__getitem__)) for x in keys)
            if copies != 1:
                values *= copies
        results.append(_rank(values, k) if k else values)
        if n <= 2048:
            previous, prior = items, values
        else:
            previous = prior = values = None
    return tuple(results)
