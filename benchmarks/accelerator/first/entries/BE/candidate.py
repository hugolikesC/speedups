"""Job-local bulk evaluation followed by on-demand fills."""

from collections import defaultdict
from operator import itemgetter


_LIMIT = 4096


def _gather(table, keys):
    return itemgetter(*keys)(table) if len(keys) > 1 else (table[keys[0]],)


def _direct(score, post, fields, items):
    if fields is None:
        return tuple(map(post, map(score, items)))
    return tuple(post(score(x, fields.__getitem__)) for x in items)


class _Memo(dict):
    __slots__ = ("score", "post", "fields", "readers", "active", "outputs")

    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields
        if fields is not None:
            self.readers = defaultdict(set)

    def read(self, name):
        self.readers[name].add(self.active)
        return self.fields[name]

    def watched(self, key):
        self.active = key
        return self.score(key, self.read)

    def __missing__(self, key):
        raw = self.score(key) if self.fields is None else self.watched(key)
        value = self.outputs.get(raw)
        if value is None:
            value = self.outputs[raw] = self.post(raw)
        self[key] = value
        return value

    def change(self, changes):
        changed = False
        for name, value in changes:
            if self.fields[name] != value:
                self.fields[name] = value
                changed = True
                # Old subscriptions elsewhere can only cause extra misses.
                for key in self.readers.pop(name, ()):
                    self.pop(key, None)
        return changed


def _seed(score, post, fields, items, memo):
    # Insertion order aligns each distinct input with its first result.
    sources = dict.fromkeys(items)
    if fields is None:
        raw = tuple(map(score, sources))
    elif memo is None:
        raw = tuple(score(x, fields.__getitem__) for x in sources)
    else:
        raw = tuple(map(memo.watched, sources))
    outputs = dict.fromkeys(raw)
    values = tuple(map(post, outputs))
    if memo is not None or len(values) < len(raw):
        outputs.update(zip(outputs, values))
        if memo is not None:
            memo.outputs = outputs
        if len(values) < len(raw):
            values = _gather(outputs, raw)
    if memo is not None:
        memo.update(zip(sources, values))
    if len(values) == len(items):
        return values
    if memo is None:
        sources.update(zip(sources, values))
        memo = sources
    return _gather(memo, items)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    memo = None
    previous = ranked = floor = None
    weak = False
    skipped = ()
    budget = _LIMIT
    answers = []
    last = len(frames) - 1
    for index, (changes, items) in enumerate(frames):
        if changes:
            if memo is None:
                fields.update(changes)
                previous = None
            elif memo.change(changes):
                previous = None
        n = len(items)
        if not n:
            answers.append(())
            previous = None
            continue
        if items == previous:
            answers.append(answers[-1])
            continue

        bypass = n > _LIMIT or (memo is None and index == last and n < 16)
        if weak and 64 <= n <= _LIMIT:
            # Keep only a small signal of possible reuse after a direct batch.
            sample = set(items[:16])
            if len(sample) == 16 and sample.isdisjoint(skipped) and not any(
                    key in memo for key in sample):
                bypass = True
                skipped = sample
        if bypass:
            values = _direct(score, post, fields, items)
        else:
            if memo is None:
                if index < last:
                    memo = _Memo(score, post, fields)
                count = raw_count = 0
                values = _seed(score, post, fields, items, memo)
            else:
                count, raw_count = len(memo), len(memo.outputs)
                values = _gather(memo, items)
            if memo is not None:
                budget -= len(memo) - count
                weak = n >= 64 and 8 * (len(memo.outputs) - raw_count) >= 7 * n
                skipped = ()
                if budget < 0:
                    memo = None
                    weak = False
                    budget = _LIMIT
        previous = items

        if not k:
            answers.append(values)
        elif values == ranked:
            answers.append(saved)
        elif k == 1:
            answers.append((values.index(max(values)),))
        else:
            if floor is not None and n > 8 * k:
                order = [i for i, value in enumerate(values) if value >= floor]
            else:
                order = []
            if len(order) < k:
                order = list(range(n))
            order.sort(key=values.__getitem__, reverse=True)
            floor = values[order[min(2 * k, len(order)) - 1]]
            ranked, saved = values, tuple(order[:k])
            answers.append(saved)
    return tuple(answers)
