"""Adaptive, instance-local evaluation of pure integer streams."""

from itertools import chain, islice, repeat


class _Reads(dict):
    """The current score's read set, with a fast path for repeated reads."""

    def __init__(self, fields):
        self.fields = fields

    def __missing__(self, name):
        self[name] = value = self.fields[name]
        return value


class _Posts(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        self[raw] = answer = self.post(raw)
        return answer


class _Answers(dict):
    """Live source keys map directly to final answers, even in watched mode."""

    def __init__(self, score, posts, fields, capacity):
        self.score = score
        self.posts = posts
        self.capacity = capacity
        self.fields = fields
        self.groups = {}
        self.users = {}
        if fields is not None:
            self.read = fields.__getitem__
            self.trace = _Reads(fields)
            self.record = self.trace.__getitem__

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif len(self) >= self.capacity:
            # All subsequent insertions in this frame will be discarded.
            raw = self.score(key, self.read)
        else:
            raw = self.score(key, self.record)
            if self.trace:
                signature = frozenset(self.trace)
                self.trace.clear()
                bucket = self.groups.get(signature)
                if bucket is None:
                    self.groups[signature] = bucket = []
                    for name in signature:
                        self.users.setdefault(name, set()).add(signature)
                bucket.append(key)
        self[key] = answer = self.posts[raw]
        return answer

    def change(self, changes):
        fields = self.fields
        for name, value in changes.items():
            if fields[name] == value:
                continue
            fields[name] = value
            affected = self.users.pop(name, None)
            if affected:
                for signature in affected:
                    # Unlink once, even if another member also changes.
                    for other in signature:
                        if other != name:
                            refs = self.users[other]
                            refs.remove(signature)
                            if not refs:
                                del self.users[other]
                    for key in self.groups.pop(signature):
                        del self[key]

    def reset(self):
        self.clear()
        self.groups.clear()
        self.users.clear()

    def trim(self):
        # Only the first capacity keys were registered with the watch index.
        limit = self.capacity
        if not limit:
            self.clear()
        elif len(self) > 2 * limit:
            # Release an oversized temporary table, including its empty slots.
            kept = tuple(islice(self.items(), limit))
            self.clear()
            self.update(kept)
        else:
            while len(self) > limit:
                self.popitem()


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    # Reverse sorting is stable, so identical values retain position order.
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        fields = None if initial is None else initial.copy()
        self.posts = _Posts(post)
        self.answers = _Answers(score, self.posts, fields, capacity)
        self.capacity = capacity
        self.k = k
        self.last = self.reply = None
        self.hot = None
        self.pilot = False
        self.post_hot = False

    def _use_table(self, items):
        size = len(items)
        if self.hot or (self.hot is None and size <= self.capacity):
            return True

        # A strided sample costs at most 24 keys. Repeated sample positions
        # and live distinct keys both predict work we can avoid.
        sample = items[::(size + 23) // 24]
        distinct = set(sample)
        repeats = len(sample) - len(distinct)
        table = self.answers
        live = sum(key in table for key in distinct) if table else 0
        if (repeats + live) * 8 >= len(sample) or (
                repeats and size >= len(sample) ** 2):
            if not live and table:
                table.reset()
            return True

        # A pilot is small and already invalidated. Search the entire frame
        # for its surviving keys so reordering does not hide returning work.
        return bool(self.pilot and table and not table.keys().isdisjoint(items))

    def _direct(self, items):
        table = self.answers
        table.reset()
        n = len(items)
        # Observe a few exact answers, including their real dependencies.
        # Neither the prefix nor the tail is evaluated a second time.
        count = min(8, (n + 31) // 32) if self.capacity >= (n + 7) // 8 else 0
        tail = iter(items)
        prefix = map(table.__getitem__, islice(tail, count))
        if table.fields is None:
            raw = map(table.score, tail)
        else:
            raw = map(table.score, tail, repeat(table.read))
        transform = self.posts.__getitem__ if self.post_hot else self.posts.post
        values = tuple(chain(prefix, map(transform, raw)))
        self.pilot = bool(count)
        self.hot = False
        post_lookups = len(table) + (n - count if self.post_hot else 0)
        return values, post_lookups

    def apply(self, items, changes):
        table = self.answers
        if changes:
            old_size = len(table)
            table.change(changes)
            if len(table) != old_size:
                self.last = self.reply = None
                if 2 * len(table) < old_size:
                    self.hot = False

        if not items:
            return ()
        if items == self.last:
            return self.reply

        self.last = self.reply = None
        n = len(items)
        prior_posts = len(self.posts)
        if self._use_table(items):
            before = len(table)
            values = tuple(map(table.__getitem__, items))
            misses = len(table) - before
            post_lookups = misses
            self.pilot = False
            overflow = len(table) > self.capacity
            self.hot = not overflow and 4 * (n - misses) >= n
            if overflow:
                table.trim()
            elif n <= self.capacity:
                self.last = items
        else:
            values, post_lookups = self._direct(items)

        if post_lookups:
            new_posts = len(self.posts) - prior_posts
            self.post_hot = bool(self.capacity and 2 * new_posts <= post_lookups)
            if len(self.posts) > self.capacity:
                self.posts.clear()

        result = _reply(values, self.k)
        if self.last is not None:
            self.reply = result
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
