"""An online map and top-k kernel with one retained positional index."""

from bisect import bisect_left, insort
from heapq import merge, nlargest, nsmallest
from itertools import islice


def _fresh(items, unique, values, k):
    """The keys of unique are in first-occurrence order."""
    n = len(items)
    d = len(unique)
    if d == 1:
        return (values[items[0]],) * n if k is None else tuple(range(k))
    seq = (values.values() if d == n and unique is values
           else map(values.__getitem__, items))
    if k is None:
        return tuple(seq)
    scores = None
    if d < n and k <= 64 and k * d <= n:
        # Search only up to the kth instance of the winning score. When one
        # key wins outright, we can search the input without expanding scores.
        best = max(unique, key=values.__getitem__)
        if k == 1:
            return (items.index(best),)
        target = values[best]
        if all(x == best or values[x] < target for x in unique):
            row = _seek(items, best, k)
        else:
            scores = list(seq)
            row = _seek(scores, target, k)
        if isinstance(row, list) and len(row) == k:
            return tuple(row)
    if scores is None:
        scores = list(seq)
    if k == 1:
        return (scores.index(max(scores)),)
    if 8 * k < n:
        return tuple(nlargest(k, range(n), key=scores.__getitem__))
    return tuple(sorted(range(n), key=scores.__getitem__, reverse=True)[:k])


def _edits(old, new):
    """Find sparse substitutions and tail edits. Abandon dense changes early."""
    n = min(len(old), len(new))
    extra = abs(len(old) - len(new))
    budget = min(24, 1 + n // 48) - extra
    if n < 64 or budget < 0:
        return None
    changed = []
    for lo in range(0, n, 128):
        hi = min(lo + 128, n)
        if old[lo:hi] != new[lo:hi]:
            for i in range(lo, hi):
                if old[i] != new[i]:
                    changed.append(i)
                    if len(changed) > budget:
                        return None
    changed.extend(range(n, n + extra))
    return changed


def _seek(items, x, limit):
    """Find at most limit occurrences, using native sequence search."""
    try:
        first = items.index(x)
    except ValueError:
        return None
    if limit == 1:
        return first
    row = [first]
    try:
        while len(row) < limit:
            row.append(items.index(x, row[-1] + 1))
    except ValueError:
        pass
    return first if len(row) == 1 else row


def _first(row):
    return row if isinstance(row, int) else row[0]


def _expand(pairs, items, positions, k):
    """Within a tie, merge occurrences in position order, up to k in total."""
    answer = []
    i = 0
    while len(answer) < k:
        score, p = pairs[i]
        row = positions[items[p]]
        i += 1
        need = k - len(answer)
        if need == 1 or isinstance(row, int):
            answer.append(p)
        elif i == len(pairs) or pairs[i][0] != score:
            answer.extend(row[:need])
        else:
            rows = [row]
            while i < len(pairs) and pairs[i][0] == score and len(rows) < need:
                row = positions[items[pairs[i][1]]]
                rows.append((row,) if isinstance(row, int) else row)
                i += 1
            answer.extend(islice(merge(*rows), need))
    return tuple(answer)


class _Layout:
    """One ordered view. Occurrences are unknown, one index, or a sorted list."""

    def __init__(self, items, keys, reply):
        self.items = items
        self.pos = keys
        self.reply = reply
        self.buffer = None
        self.scans = 0
        self.indexed = False
        self.prefix = 0
        self.front = None
        self.bound = None

    def _index(self, items):
        if self.indexed:
            return
        pos = {}
        for i, x in enumerate(items):
            row = pos.get(x)
            if row is None:
                pos[x] = i
            elif isinstance(row, int):
                pos[x] = [row, i]
            else:
                row.append(i)
        self.pos = pos
        self.indexed = True

    def _rank_index(self, items, k):
        if self.indexed:
            return
        d = len(self.pos)
        if k > 64 or d * k * 4 > len(items):
            self._index(items)
            return
        # Positions after the kth occurrence of one key can never win.
        self.prefix = k
        self.indexed = True
        if d <= 6:
            self.pos = {x: _seek(items, x, k) for x in self.pos}
            return
        rows = {x: [] for x in self.pos}
        needed = d
        for i, x in enumerate(items):
            row = rows[x]
            if len(row) < k:
                row.append(i)
                if len(row) == k:
                    needed -= 1
                    if not needed:
                        break
        self.pos = rows

    def _locate(self, items, keys):
        if self.indexed:
            return
        pos = self.pos
        missing = [x for x in keys if x in pos and pos[x] is None]
        self.scans += len(missing)
        if self.scans > 6:
            self._index(items)
            return
        limit = 1 if len(pos) == len(items) else len(items)
        for x in missing:
            pos[x] = _seek(items, x, limit)

    def move(self, items, edits):
        old = self.items
        keys = {old[p] for p in edits if p < len(old)}
        keys.update(items[p] for p in edits if p < len(items))
        if self.prefix:
            # A removed occurrence may expose a formerly invisible successor.
            if len(keys) > 6:
                self.prefix = 0
                self.indexed = False
                self._index(items)
            else:
                for x in keys:
                    row = _seek(items, x, self.prefix)
                    if row is None:
                        self.pos.pop(x, None)
                    else:
                        self.pos[x] = row
            return keys
        self._locate(old, keys)
        pos = self.pos
        for p in edits:
            if p < len(old):
                x = old[p]
                row = pos[x]
                if isinstance(row, int):
                    del pos[x]
                else:
                    row.pop(bisect_left(row, p))
                    if len(row) == 1:
                        pos[x] = row[0]
        for p in edits:
            if p < len(items):
                x = items[p]
                row = pos.get(x)
                if row is None:
                    pos[x] = p
                elif isinstance(row, int):
                    pos[x] = [min(row, p), max(row, p)]
                else:
                    insort(row, p)
        return keys

    def patch(self, items, edits, changed, values):
        n = len(items)
        if len(self.pos) == 1:
            self.buffer = None
            return (values[items[0]],) * n
        if len(changed) * 8 <= n and len(changed) * 4 <= len(self.pos):
            self._locate(items, changed)
            rows = [(self.pos[x], values[x]) for x in changed if x in self.pos]
            work = sum(1 if isinstance(r, int) else len(r) for r, _ in rows)
            if 5 * work <= n:
                buf = self.buffer
                if buf is None:
                    buf = self.buffer = list(self.reply)
                if n < len(buf):
                    del buf[n:]
                elif n > len(buf):
                    buf.extend([None] * (n - len(buf)))
                for p in edits:
                    if p < n:
                        buf[p] = values[items[p]]
                for row, value in rows:
                    if isinstance(row, int):
                        buf[row] = value
                    else:
                        for p in row:
                            buf[p] = value
                return tuple(buf)
        self.buffer = None
        return tuple(map(values.__getitem__, items))

    def rank(self, items, touched, values, k):
        # A certificate on group heads. Any omitted group's first occurrence
        # ranks after the bound. At least k retained heads suffice for k sites.
        if len(self.pos) == 1:
            self.front = self.bound = None
            return tuple(range(k))
        if k * 4 > len(items):
            self.front = self.bound = None
            scores = list(map(values.__getitem__, items))
            return tuple(sorted(range(len(items)), key=scores.__getitem__,
                                reverse=True)[:k])
        take = max(12, 2 * k)
        front = self.front
        if front is None:
            if all(self.items[i] not in touched for i in self.reply):
                cutoff = values[self.items[self.reply[-1]]]
                if all(x not in self.pos or values[x] < cutoff for x in touched):
                    return self.reply
            self._rank_index(items, k)
        else:
            bound = self.bound
            altered = False
            for x in touched:
                if x in self.pos:
                    pair = (-values[x], _first(self.pos[x]))
                    if bound is None or pair <= bound:
                        front[x] = pair
                        altered = True
                        continue
                if x in front:
                    del front[x]
                    altered = True
            if not altered:
                return self.reply
        pos = self.pos
        if front is None or len(front) < min(k, len(pos)):
            pairs = nsmallest(take, ((-values[x], _first(r)) for x, r in pos.items()))
        else:
            pairs = nsmallest(take, front.values())
        self.bound = pairs[-1] if len(pairs) < len(pos) else None
        self.front = {items[p]: (v, p) for v, p in pairs}
        return _expand(pairs, items, pos, k)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.cap = capacity
        self.values = {}
        self.posts = {}
        self.reads = {}
        self.users = {}
        self.invalid = set()
        self.pending = set()
        self.layout = None
        self.detours = 0

    def _unlink(self, x):
        for name in self.reads.pop(x, ()):
            users = self.users[name]
            users.remove(x)
            if not users:
                del self.users[name]

    def _store(self, x):
        fields = self.fields
        if fields is None:
            raw = self.score(x)
        else:
            seen = set()

            def read(field_name):
                seen.add(field_name)
                return fields[field_name]

            raw = self.score(x, read)
            if seen:
                self.reads[x] = seen
                for name in seen:
                    users = self.users.get(name)
                    if users is None:
                        self.users[name] = {x}
                    else:
                        users.add(x)
        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        self.values[x] = value
        return value

    def _shed(self, keep, incoming=()):
        # Drop surplus unpinned entries together to make room for future edits.
        surplus = self.values.keys() - keep.keys()
        surplus.difference_update(incoming)
        for x in surplus:
            self._unlink(x)
            self.invalid.discard(x)
            del self.values[x]

    def _side(self, items):
        # Oversized frames and occasional short detours leave the layout intact.
        keys = dict.fromkeys(items)
        keep = self.layout.pos if self.layout else {}
        values = self.values
        covered = keys.keys() <= values.keys()
        if covered and not self.invalid:
            return _fresh(items, keys, values, self.k)
        # Preserve the resident layout and spare slots used by repetitive
        # frames across a scan of mostly distinct, over-capacity keys.
        if (not covered and len(keep) < self.cap < len(items)
                and len(values) + len(keys) > self.cap
                and (len(keys) <= self.cap or 2 * len(keys) <= len(items))):
            self._shed(keep, keys)
        posts = self.posts
        score = self.score
        fields = self.fields

        def read(field_name):
            return fields[field_name]

        for x in keys:
            value = values.get(x)
            if value is None:
                if len(values) < self.cap:
                    value = self._store(x)
                else:
                    raw = score(x) if fields is None else score(x, read)
                    value = posts.get(raw)
                    if value is None:
                        value = posts[raw] = self.post(raw)
            elif x in self.invalid:
                self.invalid.remove(x)
                self._unlink(x)
                old = value
                value = self._store(x)
                if value != old and x in keep:
                    self.pending.add(x)
            keys[x] = value
        return _fresh(items, keys, keys, self.k)

    def _replace(self, items):
        for x in self.invalid:
            self._unlink(x)
            del self.values[x]
        self.invalid.clear()
        self.pending.clear()
        keys = dict.fromkeys(items)
        values = self.values
        if not keys.keys() <= values.keys():
            for x in keys:
                if x not in values:
                    self._store(x)
        if len(values) > self.cap:
            self._shed(keys)
        reply = _fresh(items, keys, values, self.k)
        self.layout = _Layout(items, keys, reply)
        return reply

    def _refresh(self, items, edits):
        view = self.layout
        moved = view.move(items, edits) if edits else set()
        pos = view.pos
        changed = self.pending
        values = self.values
        for x in self.invalid:
            self._unlink(x)
            old = values.pop(x)
            if x in pos and self._store(x) != old:
                changed.add(x)
        self.invalid.clear()
        for x in moved:
            if x in pos and x not in values:
                self._store(x)
        if len(values) > self.cap:
            for x in moved:
                if x not in pos and x in values:
                    self._unlink(x)
                    del values[x]
            if len(values) > self.cap:
                self._shed(pos)
        if edits or changed:
            if self.k is None:
                view.reply = view.patch(items, edits, changed, values)
            else:
                changed.update(moved)
                view.reply = view.rank(items, changed, values, self.k)
            view.items = items
            changed.clear()
        return view.reply

    def apply(self, items, changes):
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                self.invalid.update(self.users.get(name, ()))
        if not items:
            return ()
        view = self.layout
        if len(items) > self.cap:
            result = self._side(items)
        elif view is not None and (items is view.items or items == view.items):
            self.detours = 0
            if not self.invalid and not self.pending:
                return view.reply
            result = self._refresh(items, ())
        elif view is not None and len(items) * 4 < len(view.items) and self.detours < 2:
            self.detours += 1
            result = self._side(items)
        else:
            self.detours = 0
            edits = _edits(view.items, items) if view is not None else None
            result = self._replace(items) if edits is None else self._refresh(items, edits)
        if len(self.posts) > self.cap:
            posts = self.posts
            keep = list(islice(reversed(posts), (self.cap + 1) // 2))
            self.posts = {x: posts[x] for x in reversed(keep)}
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
