"""Replay certified frames and add per-key tracking only after a relevant edit."""

from collections import defaultdict
from heapq import nlargest
from operator import itemgetter
from sys import hash_info


_LIMIT = hash_info.modulus


class _Reads(dict):
    """A snapshot containing only field values that were actually requested."""

    def __missing__(self, name):
        self[name] = value = self.fields[name]
        return value


class _Memo(dict):
    def __init__(self, score, post, reads, selective=False):
        self.score = score
        self.post = post
        self.reads = reads
        self.users = defaultdict(set) if selective else None

    def read(self, name):
        self.users[name].add(self.current)
        return self.reads[name]

    def __missing__(self, item):
        small = -_LIMIT < item < _LIMIT
        if self.reads is None:
            raw = self.score(item)
        elif self.users is None or not small:
            raw = self.score(item, self.reads.__getitem__)
        else:
            self.current = item
            raw = self.score(item, self.read)
        value = self.post(raw)
        if small:
            self[item] = value
        return value


def _evaluate(score, post, reads, keys):
    if reads is None:
        return tuple(map(post, map(score, keys)))
    return tuple([post(score(x, reads.__getitem__)) for x in keys])


def _small(keys):
    # Outside this interval many distinct integers can have the same hash.
    return min(keys) > -_LIMIT and max(keys) < _LIMIT


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 32 * k < n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    reads = fields
    if initial and len(frames) > 1:
        reads = _Reads()
        reads.fields = fields

    replies = []
    previous = old_values = memo = None
    promote = True
    for step, (changes, items) in enumerate(frames):
        dirty = ()
        sparse = False
        if changes:
            if previous is not None:
                dirty = [f for f, v in changes if f in reads and reads[f] != v]
            fields.update(changes)
            if dirty:
                sparse = len(dirty) * 4 <= len(reads)
                if sparse and memo is not None and memo.users is not None:
                    before = len(memo)
                    for f in dirty:
                        del reads[f]
                        for x in memo.users.pop(f, ()):
                            memo.pop(x, None)
                    if 2 * len(memo) < before:
                        # Even one edited field can affect most keys.
                        promote = False
                        memo = None
                        reads.clear()
                else:
                    memo = None
                    reads.clear()

        same = previous == items
        if same and not dirty:
            replies.append(replies[-1])
            continue

        n = len(items)
        if n >= 16 and items[0] == items[-1] and items.count(items[0]) == n:
            values = _evaluate(score, post, reads, items[:1]) * n
            replies.append(tuple(range(k)) if k else values)
            previous, old_values = items, values
            continue

        if memo is not None and n and not same:
            # Avoid a stream of expensive misses on unrelated batches.
            if len(memo) > 4 * n or (items[0] not in memo and
                                     items[n // 2] not in memo and items[-1] not in memo):
                memo = None

        if memo is None and promote and n >= 16 and previous:
            overlap = same or (len(previous) <= 2 * n and
                               previous[0] in items and previous[-1] in items)
            if overlap and not dirty and _small(previous):
                memo = _Memo(score, post, reads)
                memo.update(zip(previous, old_values))
            elif overlap and sparse and step + 1 < len(frames):
                memo = _Memo(score, post, reads, selective=True)

        if memo is None and n >= 48:
            # A short prefix detects local repeats, a count catches long periods.
            if (len(set(items[:24])) < 24 or items.count(items[0]) > 1) and _small(items):
                keys = set(items)
                if 2 * len(keys) <= n:
                    keys = tuple(keys)
                    memo = _Memo(score, post, reads)
                    memo.update(zip(keys, _evaluate(score, post, reads, keys)))

        if memo is not None and n > 1:
            before = len(memo)
            values = itemgetter(*items)(memo)
            if before and 2 * (len(memo) - before) > n:
                promote = False
                memo = None
        else:
            values = _evaluate(score, post, reads, items)

        if not k:
            answer = values
        elif values == old_values:
            answer = replies[-1]
        else:
            answer = _rank(values, k)
        replies.append(answer)
        previous, old_values = items, values
    return tuple(replies)
