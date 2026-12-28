"""Online mapping and stable selection with a bounded prefix of runners-up."""

from bisect import bisect_left, insort
from collections import Counter, OrderedDict
from heapq import nlargest
from itertools import islice


def _tail(records, count):
    """Drop a long scan's temporary dictionary allocation along with its keys."""
    if len(records) > 2 * count:
        keys = list(islice(reversed(records), count))
        return OrderedDict((x, records[x]) for x in reversed(keys))
    while len(records) > count:
        records.popitem(last=False)
    return records


def _best(values, count):
    ids = range(len(values))
    if count * 6 < len(values):
        return nlargest(count, ids, key=values.__getitem__)
    return sorted(ids, key=values.__getitem__, reverse=True)[:count]


class _Prefix:
    """Exactly the pairs at or ahead of a fixed inclusive boundary."""

    def __init__(self, values, k):
        self.k = k
        n = len(values)
        self.limit = min(n, k + min(32, max(4, k)))
        self.sparse = max(1, min(n // 8, (2 * n) // self.limit))
        self._select(values)

    def _select(self, values):
        self.values = values
        best = _best(values, self.limit)
        self.pool = [(-values[i], i) for i in best]
        self.fence = self.pool[-1] if self.limit < len(values) else None
        self.reply = tuple(best[:self.k])

    def replace(self, values):
        """Reconcile by position even when source keys or their order changed."""
        if values == self.values:
            return
        edits = []
        for i, value in enumerate(values):
            if value != self.values[i]:
                edits.append((i, value))
                if len(edits) > self.sparse:
                    self._select(values)
                    return
        self.patch(edits)

    def patch(self, edits):
        """Apply sparse edits once per position with the fence fixed for the batch."""
        values = self.values
        pool = self.pool
        fence = self.fence
        cutoff = pool[self.k - 1]
        dirty = False
        for i, value in edits:
            before = (-values[i], i)
            after = (-value, i)
            values[i] = value
            if fence is None or before <= fence:
                pool.pop(bisect_left(pool, before))
            if fence is None or after <= fence:
                insort(pool, after)
            if before <= cutoff or after <= cutoff:
                dirty = True

        if len(pool) < self.k:
            self._select(values)
        else:
            if len(pool) > self.limit:
                del pool[self.limit:]
                self.fence = pool[-1]
            if dirty:
                self.reply = tuple(i for _, i in pool[:self.k])


class _Page:
    def __init__(self, items, values, k, prefix):
        self.items = items
        self.pending = set()
        self.positions = None
        self.watch = {}
        self.grace = 2
        self.reused = False
        if k is None:
            self.prefix = None
            self.reply = values
        else:
            if prefix is None:
                prefix = _Prefix(values, k)
            else:
                prefix.replace(values)
            self.prefix = prefix
            self.reply = prefix.reply

    def index(self, hot, cold):
        positions = self.positions = {}
        for i, x in enumerate(self.items):
            positions.setdefault(x, []).append(i)
        for x in positions:
            _, deps = hot.get(x) or cold[x]
            for name in deps:
                self.watch.setdefault(name, set()).add(x)

    def revise(self, groups, changed):
        prefix = self.prefix
        if prefix is not None and changed <= prefix.sparse:
            prefix.patch((i, value) for ids, value in groups for i in ids)
            self.reply = prefix.reply
            return
        # A heavily duplicated key can change most of the frame in one edit.
        values = list(self.reply) if prefix is None else prefix.values
        for ids, value in groups:
            for i in ids:
                values[i] = value
        if prefix is None:
            self.reply = tuple(values)
        else:
            prefix._select(values)
            self.reply = prefix.reply


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._capacity = capacity
        self._page = None
        self._cold = OrderedDict()
        self._hot = OrderedDict()
        self._posts = OrderedDict()

    def _entry(self, x, previous):
        fields = self._fields
        if fields is None:
            if previous is not None:
                return previous
            deps = None
            raw = self._score(x)
        else:
            if previous is not None:
                for name, saved in previous[1].items():
                    if fields[name] != saved:
                        break
                else:
                    return previous
            deps = {}

            def read(name):
                value = fields[name]
                deps[name] = value
                return value

            raw = self._score(x, read)

        posts = self._posts
        value = posts.get(raw)
        if value is None:
            value = posts[raw] = self._post(raw)
        else:
            posts.move_to_end(raw)
        return value, deps

    def _uncached(self, items):
        local = dict.fromkeys(items)
        score, post = self._score, self._post
        read = None if self._fields is None else self._fields.__getitem__
        posts = {}
        for x in local:
            raw = score(x) if read is None else score(x, read)
            value = posts.get(raw)
            if value is None:
                value = posts[raw] = post(raw)
            local[x] = value
        values = tuple(map(local.__getitem__, items))
        return values if self._k is None else tuple(_best(values, self._k))

    def _refresh(self, page):
        page.grace = 2
        page.reused = True
        if not page.pending:
            return page.reply

        hot, cold = self._hot, self._cold
        if page.positions is None:
            page.index(hot, cold)
        affected = set()
        for name in page.pending:
            affected.update(page.watch.get(name, ()))
        page.pending.clear()

        groups = []
        changed = 0
        for x in affected:
            store = hot if x in hot else cold
            old = store[x]
            new = self._entry(x, old)
            if new is old:
                continue
            store[x] = new
            if old[1].keys() != new[1].keys():
                for name in old[1].keys() - new[1].keys():
                    page.watch[name].remove(x)
                for name in new[1].keys() - old[1].keys():
                    page.watch.setdefault(name, set()).add(x)
            if new[0] != old[0]:
                ids = page.positions[x]
                groups.append((ids, new[0]))
                changed += len(ids)
        if groups:
            page.revise(groups, changed)
        self._posts = _tail(self._posts, self._capacity)
        return page.reply

    def _trim_sources(self, pinned):
        hot, cold, cap = self._hot, self._cold, self._capacity
        if len(hot) + len(cold) <= cap:
            return
        # The pinned keys are already last in each queue on ordinary admission.
        hot_count = sum(x in hot for x in pinned)
        quota = min(cap - (len(pinned) - hot_count), max((cap + 1) // 2, hot_count))
        keep = min(len(hot), max(quota, cap - len(cold)))
        self._hot = _tail(hot, keep)
        self._cold = _tail(cold, cap - keep)

    def apply(self, items, changes):
        page = self._page
        if changes:
            fields = self._fields
            if page is None:
                fields.update(changes)
            else:
                for name, value in changes.items():
                    if fields[name] != value:
                        fields[name] = value
                        page.pending.add(name)
        if not items:
            return ()
        if page is not None and items == page.items:
            return self._refresh(page)

        cap, k = self._capacity, self._k
        if not cap:
            return self._uncached(items)

        hot, cold = self._hot, self._cold
        n = len(items)
        # Allow a small recurring page to survive two longer excursions.
        bypass = page is not None and page.grace and (
            n > cap or n >= 4 * len(page.items)
        )
        pinned = ()
        if bypass:
            page.grace -= 1
            pinned = page.positions if page.positions is not None else dict.fromkeys(page.items)
        elif page is not None and page.reused:
            # Defer promotion of a repeated page until it is actually displaced.
            for x in page.items:
                if x in cold:
                    hot[x] = cold.pop(x)

        admit = not bypass and n <= cap
        # After the first pass the same table holds the final values.
        local = dict.fromkeys(items) if admit else Counter(items)
        for x, frequency in local.items():
            prior = hot.get(x)
            if prior is not None:
                record = self._entry(x, prior)
                if x not in pinned:
                    hot[x] = record
                    hot.move_to_end(x)
            else:
                prior = cold.get(x)
                record = self._entry(x, prior)
                if x not in pinned:
                    if prior is not None:
                        del cold[x]
                        hot[x] = record
                    elif frequency is not None and frequency > 1:
                        hot[x] = record
                    else:
                        cold[x] = record
            local[x] = record[0]

        self._posts = _tail(self._posts, cap)
        if bypass:
            # Keep the original snapshot even for keys also seen in the sweep.
            for x in pinned:
                (hot if x in hot else cold).move_to_end(x)
        elif admit:
            pinned = local
        else:
            self._page = None
        self._trim_sources(pinned)

        ordered = map(local.__getitem__, items)
        values = tuple(ordered) if k is None else list(ordered)
        if admit:
            prefix = page.prefix if page is not None and len(page.items) == n else None
            self._page = _Page(items, values, k, prefix)
            return self._page.reply
        if k is None:
            return values
        return tuple(_best(values, k))


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
