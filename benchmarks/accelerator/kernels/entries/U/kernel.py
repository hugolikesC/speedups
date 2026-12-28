"""Online map and positional ranking with shared dynamic dependency sets."""

from itertools import islice


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


def _ordered(items, values):
    # The dictionaries are built in first appearance order.
    if len(items) == len(values):
        return tuple(values.values())
    return tuple(map(values.__getitem__, items))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._k = k
        self._capacity = capacity
        self._values = {}
        self._posts = {}
        self._items = self._reply = None
        self._positions = self._head = self._bound = None

        # Each live signature is shared by its keys and its field subscriptions.
        self._groups = {}
        self._owner = {}
        self._watch = {}
        self._fields = None if initial is None else initial.copy()
        if initial is not None:
            self._seen = set()
            add = self._seen.add
            lookup = self._fields.__getitem__

            def read(name):
                add(name)
                return lookup(name)

            self._read = read

    def _join(self, key, names):
        group = self._groups.get(names)
        if group is None:
            group = self._groups[names] = (names, {})
            for field in names:
                self._watch.setdefault(field, {})[names] = None
        self._owner[key] = group[0]
        group[1][key] = None

    def _leave(self, key):
        names = self._owner.pop(key)
        members = self._groups[names][1]
        del members[key]
        if not members:
            del self._groups[names]
            for field in names:
                subscribers = self._watch[field]
                del subscribers[names]
                if not subscribers:
                    del self._watch[field]

    def _observed(self, key, previous, moves):
        seen = self._seen
        seen.clear()
        raw = self._score(key, self._read)
        if seen != previous:
            names = frozenset(seen)
            if previous is None:
                self._join(key, names)
            else:
                moves.setdefault(names, []).append(key)
        return raw

    def _commit(self, moves):
        # A key can enter another dirty group. Finish walking the old
        # partition before changing any of those membership lists.
        for names, keys in moves.items():
            for key in keys:
                self._leave(key)
                self._join(key, names)
        self._seen.clear()

    def _project(self, raw):
        result = self._posts.get(raw)
        if result is None:
            result = self._posts[raw] = self._post(raw)
        return result

    def _new_order(self, items, dirty):
        batch = dict.fromkeys(items)
        old = self._values
        fields = self._fields
        score = self._score
        project = self._project
        capacity = self._capacity
        if fields is None:
            for key in batch:
                result = old.get(key)
                batch[key] = project(score(key)) if result is None else result
        else:
            read = fields.__getitem__
            moves = {}
            owner = self._owner
            for i, key in enumerate(batch):
                result = old.get(key)
                if result is None or (dirty and owner[key] in dirty):
                    if i < capacity:
                        raw = self._observed(key, owner.get(key), moves)
                    else:
                        raw = score(key, read)
                    result = project(raw)
                batch[key] = result
            self._commit(moves)

        # An oversized frame may still fit by distinct key. Only trace
        # the first capacity keys, and retain no oversized positional data.
        if len(batch) <= capacity:
            kept = batch
        else:
            kept = dict(islice(batch.items(), capacity))
        # All retained watched keys now have owners. Equal counts prove
        # there were no deletions, including on a pure permutation.
        if len(self._owner) > len(kept):
            for key in self._owner.keys() - kept.keys():
                self._leave(key)
        self._values = kept
        self._items = items if capacity and len(items) <= capacity else None
        self._positions = None
        ordered = _ordered(items, batch)
        return ordered if self._k is None else self._rank(ordered)

    def _select(self, ordered, width):
        if self._bound is not None:
            # A previous grade is only a hint on a new order. Discard the
            # positional cutoff and count qualifiers in the new coordinates.
            hint = self._bound[0]
            higher = []
            ties = []
            for i, grade in enumerate(ordered):
                if grade > hint:
                    higher.append(i)
                elif grade == hint and len(ties) < width:
                    ties.append(i)
            if len(higher) + len(ties) >= width:
                higher.sort(key=ordered.__getitem__, reverse=True)
                if len(higher) >= width:
                    return higher[:width]
                return higher + ties[:width - len(higher)]
        return sorted(range(len(ordered)), key=ordered.__getitem__, reverse=True)[:width]

    def _rank(self, ordered):
        k = self._k
        if (self._items is not None and 2 * k < len(ordered)
                and (k > 1 or self._fields is not None)):
            # Keep reserves and an inclusive boundary for all future repairs.
            head = self._select(ordered, 2 * k)
            self._head = head
            self._bound = ordered[head[-1]], head[-1]
            return tuple(head[:k])
        self._head = self._bound = None
        positions = range(len(ordered))
        if k == 1:
            return (max(positions, key=ordered.__getitem__),)
        return tuple(sorted(positions, key=ordered.__getitem__, reverse=True)[:k])

    def _repair(self, before):
        items = self._items
        values = self._values
        k = self._k
        if self._head is None:
            return self._rank(_ordered(items, values))
        floor, end = self._bound
        for key, old in before.items():
            if old >= floor or values[key] >= floor:
                break
        else:
            return self._reply
        if len(before) * 4 >= len(values):
            return self._rank(_ordered(items, values))

        if self._positions is None:
            where = {key: [] for key in values}
            for pos, key in enumerate(items):
                where[key].append(pos)
            self._positions = where

        # Keep unchanged qualifiers and add occurrences of each edited key
        # up to the barrier. Equal values are qualified by position.
        window = 2 * k
        pool = [i for i in self._head if items[i] not in before]
        for key in before:
            grade = values[key]
            if grade >= floor:
                for pos in self._positions[key][:window]:
                    if grade == floor and pos > end:
                        break
                    pool.append(pos)
        if len(pool) < k:
            return self._rank(_ordered(items, values))
        pool.sort()
        pool.sort(key=lambda pos: values[items[pos]], reverse=True)
        if len(pool) >= window:
            del pool[window:]
            last = pool[-1]
            self._bound = values[items[last]], last
        self._head = pool
        return tuple(pool[:k])

    def _refresh(self, dirty):
        values = self._values
        moves = {}
        before = {}
        for names in dirty:
            for key in self._groups[names][1]:
                result = self._project(self._observed(key, names, moves))
                if result != values[key]:
                    before[key] = values[key]
                    values[key] = result
        self._commit(moves)
        if not before:
            return self._reply
        if self._k is None:
            return _ordered(self._items, values)
        return self._repair(before)

    def apply(self, items, changes):
        dirty = {}
        if changes:
            fields = self._fields
            for name, value in changes.items():
                if fields[name] != value:
                    fields[name] = value
                    groups = self._watch.get(name)
                    if groups:
                        dirty.update(groups)

        if items == self._items:
            if not dirty:
                return self._reply
            result = self._refresh(dirty)
        else:
            result = self._new_order(items, dirty)
        self._reply = result if self._items is not None else None

        # Frame-local post sharing may overrun the persistent budget.
        # Trim in batches to amortize rebuilding even for small overflows.
        if len(self._posts) > self._capacity:
            retain = (self._capacity + 1) // 2
            recent = list(islice(reversed(self._posts.items()), retain))
            self._posts = dict(reversed(recent))
        return result
