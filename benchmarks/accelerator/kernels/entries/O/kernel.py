"""Bounded online mapping and stable top-k selection over changing fields."""

from collections import Counter, defaultdict, deque
from heapq import nlargest
from itertools import islice


def _match(old, new, limit, reverse=False):
    """Find an exact common end using comparisons of shrinking tuple slices."""
    lo = 0
    while lo < limit:
        mid = (lo + limit + 1) // 2
        if reverse:
            equal = old[len(old)-mid:len(old)-lo] == new[len(new)-mid:len(new)-lo]
        else:
            equal = old[lo:mid] == new[lo:mid]
        if equal:
            lo = mid
        else:
            limit = mid - 1
    return lo


def _patch(old, new, edge):
    """Return retired positions, new positions, suffix shift and tie boundary."""
    limit = min(32, min(len(old), len(new)) // 5)
    shift = len(new) - len(old)
    if not shift:
        # Dispersed replacements or swaps in an otherwise unchanged order.
        moved = set()
        for start in range(0, len(old), 64):
            a, b = old[start:start+64], new[start:start+64]
            if a != b:
                moved.update(start + i for i, x in enumerate(a) if x != b[i])
                if len(moved) > limit:
                    return None
        return moved, moved, 0, 0, edge

    if abs(shift) > limit:
        return None
    shorter = min(len(old), len(new))
    begin = _match(old, new, shorter)
    tail = _match(old, new, shorter - begin, True)
    end = len(old) - tail
    if max(end, end + shift) - begin > limit:
        return None
    # Hidden positions begin at or after edge on an equal score. If
    # that edge lands inside the deletion, advance it to the suffix.
    if edge >= begin:
        edge = max(edge, end) + shift
    return range(begin, end), range(begin, end + shift), end, shift, edge


def _fresh(items, values, width):
    scores = tuple(map(values.__getitem__, items))
    if width * 8 < len(items):
        return nlargest(width, range(len(items)), key=scores.__getitem__)
    return sorted(range(len(items)), key=scores.__getitem__, reverse=True)[:width]


def _repair(items, values, before, head, cutoff, patch, width, k):
    """Certify an exact new prefix without assigning scores to every position."""
    gone, added, end, shift, edge = patch
    crossings = []
    relevant = False
    for key, old in before.items():
        new = values[key]
        if old == new:
            continue
        if old >= cutoff or new >= cutoff:
            relevant = True
        # Only an upward crossing can promote a hidden occurrence.
        if old <= cutoff <= new:
            crossings.append(key)
            if len(crossings) > 3:
                return None
    if not relevant and not gone and not added:
        return head

    pool = {p + shift if p >= end else p for p in head if p not in gone}
    pool.update(added)
    for key in crossings:
        # The first width occurrences dominate every later copy of this key.
        start = 0
        stop = edge if values[key] == cutoff else len(items)
        for _ in range(width):
            try:
                pos = items.index(key, start, stop)
            except ValueError:
                break
            pool.add(pos)
            start = pos + 1
    if len(pool) * 2 > len(items):
        return None
    eligible = []
    for pos in pool:
        score = values[items[pos]]
        if score > cutoff or (score == cutoff and pos < edge):
            eligible.append(pos)
    if len(eligible) < k:
        return None
    eligible.sort(key=lambda i: (-values[items[i]], i))
    return eligible[:width]


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.k, self.capacity = k, capacity
        self.values, self.posts = {}, {}
        self.raw_order = deque()
        self.deps, self.users = {}, defaultdict(set)
        self.previous = self.members = self.answer = self.head = self.cutoff = None

    def _drop(self, key):
        value = self.values.pop(key)
        if self.fields is not None:
            for name in self.deps.pop(key):
                self.users[name].remove(key)
        return value

    def _invalidate(self, changes):
        affected = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                affected.update(self.users.get(name, ()))
        if not affected:
            return {}
        if len(affected) == len(self.values):
            before, self.values = self.values, {}
            self.deps.clear()
            self.users.clear()
            return before
        return {key: self._drop(key) for key in affected}

    def _edit_counts(self, items, gone, added):
        # A prefix always carries counts. Only the edited slots change them.
        counts = self.members
        for pos in gone:
            key = self.previous[pos]
            if counts[key] == 1:
                del counts[key]
            else:
                counts[key] -= 1
        for pos in added:
            counts[items[pos]] += 1
        return counts

    def _fill(self, keys, keep):
        values, posts = self.values, self.posts
        fields, score, post = self.fields, self.score, self.post

        def read(name):
            trace.add(name)
            return fields[name]

        for key in keys:
            if key in values:
                continue
            if fields is None:
                raw = score(key)
            elif not self.capacity or (keep is not None and key not in keep):
                raw = score(key, fields.__getitem__)
            else:
                trace = set()
                raw = score(key, read)
                self.deps[key] = trace
                for name in trace:
                    self.users[name].add(key)
            final = posts.get(raw)
            if final is None:
                final = posts[raw] = post(raw)
                if self.capacity:
                    self.raw_order.append(raw)
            values[key] = final

    def _trim(self, members, keep, gone=()):
        cap = self.capacity
        if not cap:
            self.values.clear()
            self.posts.clear()
            return
        # At a full cache a replacement can evict its old source cheaply.
        if len(self.values) > cap:
            for pos in gone:
                x = self.previous[pos]
                if x not in members and x in self.values:
                    self._drop(x)
                    if len(self.values) <= cap:
                        break
        if len(self.values) > cap:
            live = members if keep is None else keep
            self.values = {x: self.values[x] for x in live}
            if self.fields is not None:
                self.users.clear()
                self.deps = {x: self.deps[x] for x in live}
                for x, names in self.deps.items():
                    for name in names:
                        self.users[name].add(x)
        if len(self.posts) > 2 * cap:
            # Deleting many dict entries could strand a frame-sized allocation.
            self.raw_order = deque(islice(reversed(self.raw_order), cap))
            self.raw_order.reverse()
            self.posts = {raw: self.posts[raw] for raw in self.raw_order}
        else:
            while len(self.posts) > cap:
                del self.posts[self.raw_order.popleft()]

    def apply(self, items, changes):
        before = self._invalidate(changes) if changes else {}
        same = items is self.previous or items == self.previous
        if same and not before:
            return self.answer
        n, cap, k = len(items), self.capacity, self.k
        retain = bool(cap) and n <= cap
        incremental = retain and k is not None and 4 * (k + 8) <= n
        patch = None
        if incremental and self.head is not None and len(before) * 3 <= n:
            edge = self.head[-1] + 1
            patch = ((), (), 0, 0, edge) if same else _patch(self.previous, items, edge)

        if same:
            members = self.members
        elif patch is not None:
            members = self._edit_counts(items, patch[0], patch[1])
        else:
            members = Counter(items) if incremental else dict.fromkeys(items)
        keep = set(islice(members, cap)) if cap and len(members) > cap else None
        # Stale keys absent from this frame need no recomputation.
        if before:
            before = {x: v for x, v in before.items() if x in members}
        if same and not before:
            return self.answer

        if len(before) * 3 > len(members):
            patch = None

        if same or patch is not None:
            self._fill(before, keep)
            if not same:
                self._fill((items[p] for p in patch[1]), keep)
        else:
            self._fill(members, keep)

        # Dependencies may have changed even when post conceals every edit.
        if same and patch is None and all(self.values[x] == old for x, old in before.items()):
            self._trim(members, keep)
            return self.answer

        head = None
        if k is None:
            answer = tuple(map(self.values.__getitem__, items))
        else:
            width = k + 8 if incremental else k
            if patch is not None:
                head = _repair(items, self.values, before, self.head, self.cutoff, patch, width, k)
            if head is None:
                head = _fresh(items, self.values, width)
            answer = self.answer if head is self.head else tuple(head[:k])

        self._trim(members, keep, patch[0] if patch is not None else ())
        if retain:
            self.previous, self.members, self.answer = items, members, answer
            self.head = head if incremental else None
            self.cutoff = self.values[items[head[-1]]] if incremental else None
        else:
            self.previous = self.members = self.answer = self.head = self.cutoff = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
