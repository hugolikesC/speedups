"""Online maps with adaptive key reuse, positional reuse and optional ranking."""

from heapq import nlargest
from itertools import islice, repeat
from operator import eq


def _sample(xs):
    if len(xs) <= 32:
        return xs
    # Include a local run as well as separated positions.
    step = (len(xs) - 16) // 16
    return xs[:16] + xs[16:16 + 16 * step:step]


def _prefer_cache(sample, n, bank, hot, prior=()):
    if not sample:
        return False
    unique = set(sample)
    duplicates = len(sample) - len(unique)
    if bank:
        known = sum(map(bank.__contains__, unique))
    elif prior:
        # A previous direct frame gives evidence even before indexing it.
        known = len(unique.intersection(_sample(prior)))
    else:
        known = 0
    # Collisions in a small sample can imply many more in the full input.
    evidence = known + duplicates * (3 if n >= 96 else 1)
    return evidence * (4 if hot else 2) >= len(sample)


def _rank(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if 12 * k < len(values):
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _edits(old, new):
    # Check every block. The sample only decides whether to attempt this.
    limit = max(4, len(new) // 32)
    edits = []
    for start in range(0, len(new), 32):
        if old[start:start + 32] != new[start:start + 32]:
            for i in range(start, min(len(new), start + 32)):
                if old[i] != new[i]:
                    edits.append(i)
                    if len(edits) > limit:
                        return None
    return edits


class _Posts(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, value):
        final = self[value] = self.post(value)
        return final

    def bound(self, capacity):
        if len(self) > capacity:
            keep = {x: self[x] for x in islice(reversed(self), capacity)}
            self.clear()
            self.update(keep)


class _Sources(dict):
    """Each entry stores a final result. Group tracked keys by exact read set."""

    def __init__(self, score, fields, posts):
        self.score = score
        self.fields = fields
        self.posts = posts
        self.groups = {}
        self.coarse = False

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif self.coarse:
            raw = self.score(key, fields.__getitem__)
        else:
            seen = set()

            def read(name):
                seen.add(name)
                return fields[name]

            raw = self.score(key, read)
            if seen:
                self.groups.setdefault(frozenset(seen), set()).add(key)
        value = self[key] = self.posts[raw]
        return value

    def reset(self):
        self.clear()
        self.groups.clear()
        self.coarse = False

    def expire(self, changed):
        if self.coarse:
            # Promoted direct replies did not collect a dependency trace.
            self.reset()
            return True
        invalid = False
        for names in tuple(self.groups):
            if not names.isdisjoint(changed):
                invalid = True
                for key in self.groups.pop(names):
                    del self[key]
        return invalid

    def restrict(self, keys, vals):
        keep = dict(zip(keys, vals))
        self.clear()
        self.update(keep)
        groups = {}
        live = set(keep)
        for names, members in self.groups.items():
            retained = members.intersection(live)
            if retained:
                groups[names] = retained
        self.groups = groups


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.posts = _Posts(post)
        self.sources = _Sources(score, self.fields, self.posts)
        self.hot = self.post_hot = False
        self.cooldown = 0
        self.keys = self.values = ()
        self.reply = None

    def _direct(self, items):
        bank = self.sources
        if bank:
            bank.reset()
        if self.fields is None:
            raw = map(bank.score, items)
        else:
            raw = map(bank.score, items, repeat(self.fields.__getitem__))
        if len(items) < 16 and not self.posts:
            return tuple(map(self.posts.post, raw)), 0
        raw = tuple(raw)
        if _prefer_cache(_sample(raw), len(raw), self.posts, self.post_hot):
            return tuple(map(self.posts.__getitem__, raw)), len(raw)
        return tuple(map(self.posts.post, raw)), 0

    def _patch(self, items, edits):
        values = list(self.values)
        k = self.k
        reuse_rank = k is not None
        if reuse_rank:
            last = self.reply[-1]
            bound = values[last]
        bank = self.sources
        indexed = bool(bank)
        for i in edits:
            x = items[i]
            if indexed:
                new = bank[x]
            elif self.fields is None:
                new = self.posts.post(bank.score(x))
            else:
                new = self.posts.post(bank.score(x, self.fields.__getitem__))
            old = values[i]
            if reuse_rank and new != old:
                # A changed winner or a possible entrant requires reranking.
                best = max(old, new)
                if best > bound or (best == bound and i <= last):
                    reuse_rank = False
            values[i] = new
        result = tuple(values)
        return result, self.reply if reuse_rank else _rank(result, k)

    def apply(self, items, changes):
        bank = self.sources
        safe = True
        if changes:
            fields = self.fields
            changed = {name for name, new in changes.items() if fields[name] != new}
            if changed:
                fields.update(changes)
                safe = False
                if bank:
                    trained = not bank.coarse
                    safe = not bank.expire(changed)
                    if trained and not bank and not self.hot:
                        # The previous cold trace was entirely invalidated.
                        # Do not keep training on stale key overlap alone.
                        self.cooldown = 3

        n = len(items)
        complete = self.reply is not None and n == len(self.keys)
        if complete and safe and self.keys == items:
            self.hot = True
            return self.reply

        post_start = len(self.posts)
        sample = _sample(items)
        edits = None
        if complete and safe and n >= 64:
            aligned = sum(map(eq, sample, _sample(self.keys)))
            if 8 * aligned >= 7 * len(sample):
                edits = _edits(self.keys, items)

        if edits is not None:
            before = len(bank)
            values, reply = self._patch(items, edits)
            misses = len(bank) - before if before else len(edits)
            post_calls = misses if before else 0
        else:
            prior = self.keys if safe or not self.cooldown else ()
            if _prefer_cache(sample, n, bank, self.hot, prior):
                if not bank and safe and self.keys:
                    bank.update(zip(self.keys, self.values))
                    bank.coarse = self.fields is not None
                if not self.capacity:
                    bank.coarse = True
                before = len(bank)
                values = tuple(map(bank.__getitem__, items))
                misses = post_calls = len(bank) - before
            else:
                values, post_calls = self._direct(items)
                misses = n
            if complete and values == self.values:
                reply = self.reply
            else:
                reply = _rank(values, self.k)

        cap = self.capacity
        if not cap:
            bank.reset()
            self.posts.clear()
            return reply

        if self.cooldown:
            self.cooldown -= 1
        # Full key and post hit counts, including all within-frame reuse.
        self.hot = n > 0 and 2 * (n - misses) >= n
        if post_calls:
            self.post_hot = 2 * (post_calls - (len(self.posts) - post_start)) >= post_calls
        self.posts.bound(cap)
        self.keys = items[:cap]
        self.values = values[:cap]
        self.reply = reply if n <= cap else None
        if len(bank) > cap:
            bank.restrict(self.keys, self.values)
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
