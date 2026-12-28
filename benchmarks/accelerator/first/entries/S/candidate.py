"""Choose between mapping, caching the whole pipeline and caching only post."""


_LIMIT = 4096


class _Memo(dict):
    __slots__ = ("first", "second", "fields")

    def __missing__(self, key):
        if self.fields is None:
            value = self.first(key)
        else:
            value = self.first(key, self.fields.__getitem__)
        if self.second is not None:
            value = self.second(value)
        if len(self) < _LIMIT:
            self[key] = value
        return value


def _plan(keys, prior):
    """Sampling affects only the decision to build or keep an exact table."""
    n = len(keys)
    # Neighbouring keys at each end also catch small shifts of a window.
    probe = keys if n <= 32 else keys[:4] + keys[4:-4:((n + 15) // 24)] + keys[-4:]
    sample = set(probe)
    m = len(probe)
    duplicates = m - len(sample)
    # The same number of observed repeats suggests more reuse in a long frame.
    need = max(2, min((m + 2) // 3, (m * m + n - 1) // n))
    overlap = 0
    if prior is not None and len(prior[0]) <= 4 * n:
        old, answers, seen, table = prior
        if seen is None:
            # Last admission failed. Require strong within-frame evidence.
            return sample, (_Memo() if 3 * duplicates >= m else None)
        if table is not None:
            if duplicates >= need or 3 * sum(x in table for x in sample) >= m:
                return sample, table
            return sample, None
        if len(old) <= _LIMIT:
            overlap = len(sample & seen)
    if duplicates + overlap < need:
        return sample, None
    table = _Memo()
    if overlap:
        table.update(zip(old, answers))
    return sample, table


def _lookup(keys, sample, table, first, second=None, fields=None):
    table.first, table.second, table.fields = first, second, fields
    before = len(table)
    n = len(keys)
    if len(sample) == 1 and keys.count(keys[0]) == n:
        answers = (table[keys[0]],) * n
    else:
        answers = tuple(map(table.__getitem__, keys))
    size = len(table)
    if size == _LIMIT or size > 4 * n or 2 * (size - before) > n:
        return answers, None, None
    return answers, sample, table


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if k <= 4 and n >= 96:
        below = min(values) - 1
        remaining = list(values)
        winners = []
        for _ in range(k):
            i = remaining.index(max(remaining))
            winners.append(i)
            remaining[i] = below
        return tuple(winners)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    replies = []
    last = source = projection = ranked = None
    for changes, items in frames:
        if changes and any(fields[name] != value for name, value in changes):
            fields.update(changes)
            source = last = None
        if items == last:
            replies.append(replies[-1])
            continue
        last = items
        if len(items) < 24:
            source = projection = None
            if fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            sample, table = _plan(items, source)
            if table is not None:
                values, sample, table = _lookup(items, sample, table, score, post, fields)
                projection = None
            else:
                # New keys can still collapse to a small set of raw scores.
                if fields is None:
                    raw = tuple(map(score, items))
                else:
                    raw = [score(x, fields.__getitem__) for x in items]
                if projection is not None and raw == projection[0]:
                    source = (items, projection[1], sample, None)
                    replies.append(replies[-1])
                    continue
                seen, cache = _plan(raw, projection)
                if cache is None:
                    values = tuple(map(post, raw))
                else:
                    values, seen, cache = _lookup(raw, seen, cache, post)
                projection = (raw, values, seen, cache)
            source = (items, values, sample, table)
        if k:
            replies.append(replies[-1] if values == ranked else _top(values, k))
            ranked = values
        else:
            replies.append(values)
    return tuple(replies)
