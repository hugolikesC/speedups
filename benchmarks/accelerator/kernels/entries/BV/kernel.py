"""Online map and ranking with dependency invalidation and position buckets."""

from bisect import bisect_left, insort
from collections import OrderedDict, defaultdict
from itertools import chain, islice


def _winners(levels, k):
    """Each level contains increasing position IDs, including repeated keys."""
    if k == 1:
        return (levels[max(levels)][0],)
    order = sorted(levels, reverse=True)
    first = levels[order[0]]
    if len(first) >= k:
        return tuple(first[:k])
    if len(order) <= 16:
        answer = first.copy()
        for score in order[1:]:
            group = levels[score]
            need = k - len(answer)
            if len(group) >= need:
                answer.extend(group[:need])
                break
            answer.extend(group)
        return tuple(answer)
    return tuple(islice(chain.from_iterable(map(levels.__getitem__, order)), k))


def _move(levels, moves):
    """Repair the buckets and report whether their order might have changed."""
    if len(moves) == 1:
        old, new, sites = moves[0]
        if len(levels[old]) == len(sites) and new not in levels:
            levels[new] = levels.pop(old)
            if len(levels) <= 16:
                low, high = (old, new) if old < new else (new, old)
                return any(low < score < high for score in levels)
            return True
    departing, arriving = defaultdict(list), defaultdict(list)
    for old, new, sites in moves:
        departing[old].extend(sites)
        arriving[new].extend(sites)

    for score, gone in departing.items():
        group = levels[score]
        if len(gone) == len(group):
            del levels[score]
        elif len(gone) <= 8:
            for pos in gone:
                group.pop(bisect_left(group, pos))
        else:
            remaining = set(group)
            remaining.difference_update(gone)
            levels[score] = sorted(remaining)
    for score, added in arriving.items():
        group = levels.get(score)
        if group is None:
            added.sort()
            levels[score] = added
        elif len(added) <= 8:
            for pos in added:
                insort(group, pos)
        else:
            group.extend(added)
            group.sort()
    return True


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else dict(initial)
        self.k = k
        self.capacity = capacity
        self.values = {}
        self.posted = OrderedDict()
        self.support = {}
        self.readers = defaultdict(set)
        self.layout = self.reply = self.sites = self.levels = None
        self.vector = None

    def _edit(self, changes):
        """Detach stale traces, retaining old final values for comparison."""
        dirty = set()
        fields = self.fields
        readers = self.readers
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                group = readers.pop(name, None)
                if group:
                    dirty.update(group)
        old = {}
        for key in dirty:
            old[key] = self.values.pop(key)
            for name in self.support.pop(key):
                group = readers.get(name)
                if group is not None:
                    group.remove(key)
                    if not group:
                        del readers[name]
        return old

    def _fill(self, keys):
        values, posted = self.values, self.posted
        score, post, fields = self.score, self.post, self.fields
        # On overflow only the first capacity distinct requested keys can
        # survive. A later miss beyond this budget needs no registration.
        track = min(self.capacity, len(keys))

        def read(name):
            used.add(name)
            return fields[name]

        for key in keys:
            if key in values:
                continue
            if fields is None:
                raw = score(key)
            elif track:
                track -= 1
                used = set()
                raw = score(key, read)
                self.support[key] = tuple(used)
                for name in used:
                    self.readers[name].add(key)
            else:
                raw = score(key, fields.__getitem__)
            final = posted.get(raw)
            if final is None:
                final = posted[raw] = post(raw)
            values[key] = final

    def _trim(self, items):
        limit = self.capacity
        if not limit:
            self.posted.clear()
            self.values.clear()
            return
        cache = self.posted
        if len(cache) > 2 * limit:
            # A very wide one-off frame should not leave oversized storage.
            self.posted = OrderedDict(islice(cache.items(), len(cache) - limit, None))
        else:
            while len(cache) > limit:
                cache.popitem(last=False)
        if len(self.values) <= limit:
            return

        # Keep all current keys when the frame fits. Rebuild both directions
        # to release overlarge temporary dictionaries and reader sets.
        values, support, readers = {}, {}, defaultdict(set)
        for key in items:
            if key in values:
                continue
            values[key] = self.values[key]
            if self.fields is not None:
                support[key] = self.support[key]
                for name in support[key]:
                    readers[name].add(key)
            if len(values) == limit:
                break
        self.values, self.support, self.readers = values, support, readers

    def _patch(self, old, cutoff):
        sites = self.sites
        active = [x for x in old if x in sites]
        if not active:
            return
        self._fill(active)
        values = self.values
        moves = [(old[x], values[x], sites[x]) for x in active if old[x] != values[x]]
        if not moves:
            return

        if self.k is None:
            result = self.vector
            for _, value, positions in moves:
                for pos in positions:
                    result[pos] = value
            self.reply = tuple(result)
            return

        last = self.reply[-1]
        visible = False
        for before, after, positions in moves:
            high = max(before, after)
            if high > cutoff or (high == cutoff and positions[0] <= last):
                visible = True
                break

        if _move(self.levels, moves) and visible:
            self.reply = _winners(self.levels, self.k)

    def apply(self, items, changes):
        same = self.layout is items or self.layout == items
        if same and not changes:
            return self.reply
        if same and self.k is not None:
            cutoff = self.values[items[self.reply[-1]]]
        else:
            cutoff = None
        old = self._edit(changes) if changes else None
        if same:
            if old:
                self._patch(old, cutoff)
                self._trim(items)
            return self.reply

        self.layout = self.reply = self.sites = self.levels = self.vector = None
        self._fill(items)
        retain = self.capacity and len(items) <= self.capacity
        if retain and self.fields:
            # Build both indexes in current position order. Subsequent
            # local edits can go directly from a field to the affected sites.
            sites = self.sites = defaultdict(list)
            if self.k is None:
                for pos, key in enumerate(items):
                    sites[key].append(pos)
                self.vector = list(map(self.values.__getitem__, items))
                answer = tuple(self.vector)
            else:
                values = self.values
                levels = self.levels = defaultdict(list)
                for pos, key in enumerate(items):
                    sites[key].append(pos)
                    levels[values[key]].append(pos)
                answer = _winners(levels, self.k)
        else:
            scores = tuple(map(self.values.__getitem__, items))
            if self.k is None:
                answer = scores
            else:
                order = sorted(range(len(items)), key=scores.__getitem__, reverse=True)
                answer = tuple(order[:self.k])
        self._trim(items)
        if retain:
            self.layout, self.reply = items, answer
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
