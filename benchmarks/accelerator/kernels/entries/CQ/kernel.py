"""Online integer batches with separate source and post admission budgets."""

from collections import defaultdict
from heapq import nlargest
from itertools import compress, islice, repeat
from operator import ne


def _take(pool, n):
    """Split off up to n arbitrary members, consuming the original pool."""
    if n >= len(pool):
        return pool, set()
    return {pool.pop() for _ in range(n)}, pool


class _Bank:
    """One reuse buys protection against one eviction attempt."""

    def __init__(self, capacity, compute, forget=None):
        self.limit = capacity
        self.compute = compute
        self.forget = forget
        self.data = {}
        self.cold = set()
        self.paid = set()
        self.cursor = 0

    def promote(self, keys):
        self.cold.difference_update(keys)
        self.paid.update(keys)

    def drop(self, victims):
        # The caller removed these from both credit pools already.
        if len(victims) == len(self.data):
            self.data.clear()
            victims = None
        else:
            for key in victims:
                del self.data[key]
        if self.forget is not None:
            self.forget(victims)

    def _admit(self, hits, missing, pressure):
        # Pin all present hits. Spend credits only on absent keys, up
        # to the size of the overflow, independent of the order of items.
        self.cold.difference_update(hits)
        self.paid.difference_update(hits)
        victims, self.cold = _take(self.cold, pressure)
        aging, self.paid = _take(self.paid, pressure)
        short = pressure - len(victims)
        if short and len(hits) >= 3 * len(missing) and len(hits) + len(missing) <= self.limit:
            # Complete a mostly resident working set, so the next frame can replay.
            extra, aging = _take(aging, short)
            victims.update(extra)
        self.cold.update(aging)
        self.paid.update(hits)
        if victims:
            self.drop(victims)
        room = self.limit - len(self.data)
        if room >= len(missing):
            return missing
        if not room:
            return set()
        # Vary the probationary subset on successive oversized sweeps.
        size = len(missing)
        start = self.cursor % size
        stop = start + room
        admitted = set(islice(missing, start, min(size, stop)))
        if stop > size:
            admitted.update(islice(missing, stop - size))
        self.cursor = stop % size
        return admitted

    def lookup(self, wanted):
        """Return the frame lookup and whether all its keys are resident."""
        if not self.data:
            hits = set()
        elif wanted <= self.paid:
            return self.data, True
        else:
            hits = wanted & self.paid
            hits.update(wanted & self.cold)
        if len(hits) == len(wanted):
            self.promote(wanted)
            return self.data, True
        missing = wanted - hits if hits else wanted
        pressure = len(self.data) + len(missing) - self.limit
        if pressure > 0:
            admitted = self._admit(hits, missing, pressure)
        else:
            self.promote(hits)
            admitted = missing
        # Freeze one traversal for both halves of every key/result zip.
        order = tuple(missing)
        fresh = self.compute(order, order if admitted is missing else admitted, len(hits))
        self.cold.update(admitted)
        if admitted is missing:
            if self.data:
                self.data.update(fresh)
            else:
                self.data = fresh
            return self.data, True

        # Oversized frames never enlarge the retained dictionary with rejects.
        if admitted:
            self.data.update({key: fresh[key] for key in admitted})
        if hits:
            if len(self.data) <= len(wanted):
                fresh.update(self.data)
            else:
                fresh.update({key: self.data[key] for key in hits})
        return fresh, False


def _uncached(inputs, evaluate):
    # Keep first occurrence order so distinct batches need no scatter.
    keys = dict.fromkeys(inputs)
    output = tuple(evaluate(keys))
    if len(keys) == len(inputs):
        return output
    table = dict(zip(keys, output))
    return tuple(map(table.__getitem__, inputs))


def _rank(values, k, previous, head):
    """Maintain a certified prefix. Its tail is a reserve for sparse changes."""
    n = len(values)
    limit = k
    if n >= 64 and k * 4 <= n and previous is not None:
        limit += min(32, k + 4)
        if head and len(previous) == n:
            budget = n // 16
            edits = list(islice(compress(range(n), map(ne, values, previous)), budget + 1))
            if not edits:
                return head
            if len(edits) <= budget:
                # Every unchanged outsider is below the old score/position cut.
                # Preserve the certificate even when the last winner declined.
                cut = head[-1]
                threshold = previous[cut]
                pool = sorted(set(head).union(edits))
                pool.sort(key=values.__getitem__, reverse=True)
                del pool[limit:]
                while pool:
                    j = pool[-1]
                    if values[j] > threshold or (values[j] == threshold and j <= cut):
                        break
                    pool.pop()
                if len(pool) >= k:
                    return tuple(pool)
    if limit == 1:
        return (max(range(n), key=values.__getitem__),)
    if limit * 12 <= n:
        return tuple(nlargest(limit, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:limit])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.limit = capacity
        self.sources = _Bank(capacity, self._fill, self._forget if initial else None)
        self.posts = _Bank(capacity, self._finish)
        self.reads = {}
        self.reverse = defaultdict(set)
        self.coarse = set()
        self.previous_items = self.previous_keys = self.reply = None
        self.previous_values = self.head = ()
        self.replayed = False

    def _forget(self, keys):
        if keys is None:
            self.reads.clear()
            self.reverse.clear()
            self.coarse.clear()
            return
        self.coarse.difference_update(keys)
        for key in keys:
            for field in self.reads.pop(key, ()):
                self.reverse[field].remove(key)

    def _replace(self, changes):
        dirty = set()
        changed = False
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                dirty.update(self.reverse.get(field, ()))
                changed = True
        if changed:
            dirty.update(self.coarse)
        if dirty:
            bank = self.sources
            bank.cold.difference_update(dirty)
            bank.paid.difference_update(dirty)
            bank.drop(dirty)
        return dirty

    def _raw(self, keys):
        if self.fields is None:
            return map(self.score, keys)
        return map(self.score, keys, repeat(self.fields.__getitem__))

    def _trace(self, keys, admitted):
        used = set()
        fields = self.fields
        score = self.score

        def read(name):
            used.add(name)
            return fields[name]

        simple = fields.__getitem__
        for key in keys:
            if admitted is not keys and key not in admitted:
                yield score(key, simple)
                continue
            value = score(key, read)
            if used:
                self.reads[key] = tuple(used)
                for name in used:
                    self.reverse[name].add(key)
                used.clear()
            yield value

    def _finish(self, keys, admitted, hits):
        return dict(zip(keys, map(self.post, keys)))

    def _fill(self, keys, admitted, hits):
        # On near rewrites, invalidate all new entries on any field edit.
        # An invalidated key still in demand counts towards detecting reuse.
        overlap = hits + self.invalid_in_use
        sweep = self.had_stock and len(keys) >= 32 and overlap * 8 < len(keys) + hits
        if self.fields and admitted and not sweep:
            raw = tuple(self._trace(keys, admitted))
        else:
            if self.fields:
                self.coarse.update(admitted)
            raw = tuple(self._raw(keys))
        posted, _ = self.posts.lookup(set(raw))
        return dict(zip(keys, map(posted.__getitem__, raw)))

    def apply(self, items, changes):
        self.had_stock = bool(self.sources.data)
        dirty = self._replace(changes) if changes else None
        if not self.limit:
            raw = _uncached(items, self._raw)
            values = _uncached(raw, lambda keys: map(self.post, keys))
            if self.k is None:
                return values
            return _rank(values, self.k, None, ())

        same = items == self.previous_items
        wanted = self.previous_keys if same else set(items)
        removed = wanted & dirty if dirty else None
        self.invalid_in_use = len(removed) if removed else 0
        if same:
            # Every key in the saved frame was resident. Each invalidation
            # freed its own slot, so no admission contest is needed here.
            if not self.replayed:
                self.sources.promote(wanted)
                self.replayed = True
            elif removed:
                self.sources.paid.update(removed)
            if not removed:
                return self.reply
            order = tuple(removed)
            table = self.sources.data
            table.update(self._fill(order, order, len(wanted) - len(order)))
            resident = True
        else:
            table, resident = self.sources.lookup(wanted)
        values = tuple(map(table.__getitem__, items))
        save = resident and len(items) <= self.limit
        if self.k is None:
            reply = values
        else:
            prior = self.previous_values if save else None
            head = _rank(values, self.k, prior, self.head)
            reply = head[:self.k]
            self.previous_values = values if save else ()
            self.head = head if save else ()

        self.previous_items = items if save else None
        self.previous_keys = wanted if save else None
        self.reply = reply if save else None
        self.replayed = same
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
