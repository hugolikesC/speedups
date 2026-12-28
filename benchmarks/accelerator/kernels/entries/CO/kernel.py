"""Online mapping and stable ranking with exact run and period reuse."""

from collections import defaultdict
from itertools import islice


class _Values(dict):
    """Final values by source key, with a separate cache for the pure post step."""

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.limit = capacity
        self.posts = {}
        self.reads = {}
        self.users = defaultdict(set)
        self.pending = []

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif not self.limit:
            raw = self.score(key, fields.__getitem__)
        else:
            seen = set()

            def read(field):
                seen.add(field)
                return fields[field]

            raw = self.score(key, read)
            self.reads[key] = seen
            self.pending.append(key)

        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        self[key] = value
        return value

    def _remove(self, key):
        del self[key]
        if self.fields is not None:
            for field in self.reads.pop(key):
                self.users[field].remove(key)

    def change(self, changes):
        if not changes:
            return ()
        bad = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                bad.update(self.users.get(field, ()))
        for key in bad:
            self._remove(key)
        return bad

    def trim(self, items, old, plan):
        size = self.limit
        if not size:
            self.clear()
            self.posts.clear()
            return
        if len(self.posts) > size:
            # Leave room for the next few edits instead of copying the
            # entire post dictionary on every miss at capacity.
            recent = islice(reversed(self.posts), (size + 1) // 2)
            self.posts = {x: self.posts[x] for x in recent}

        if len(self) > size and plan is not None:
            # A single substitution in a full frame often displaces just
            # one key. Check for duplicates before dropping its subscription.
            shift, edits = plan
            if not shift and len(edits) <= 2:
                for j in edits:
                    if j < len(old) and old[j] in self and old[j] not in items:
                        self._remove(old[j])

        link = self.pending
        if len(self) > size:
            # All keys in a retained frame must remain subscribed, including
            # ones copied as runs without a dictionary lookup.
            keep = dict.fromkeys(items) if len(items) <= size else islice(reversed(self), size)
            current = {x: self[x] for x in keep}
            self.clear()
            self.update(current)
            if self.fields is not None:
                self.reads = {x: self.reads[x] for x in current}
                self.users.clear()
                link = current
        # Record reverse edges only for entries that survived trimming.
        for x in link:
            for field in self.reads[x]:
                self.users[field].add(x)
        self.pending.clear()


def _period(items):
    """Probe short repeats. Equal overlapping slices prove the entire period."""
    n = len(items)
    if n < 16:
        return 0
    limit = min(48, n // 2)
    start = 1
    for _ in range(4):
        try:
            p = items.index(items[0], start, limit + 1)
        except ValueError:
            break
        if items[1:6] == items[p+1:p+6] and items[p:] == items[:-p]:
            return p
        start = p + 1
    return 0


def _period_rank(block, n, k):
    # Each score group emits matching offsets in increasing position order
    # across whole copies and the final partial copy.
    groups = {}
    for i, value in enumerate(block):
        groups.setdefault(value, []).append(i)
    if len(groups) == 1:
        return tuple(range(k))
    leaders = []
    for value in sorted(groups, reverse=True):
        offsets = groups[value]
        for base in range(0, n, len(block)):
            for offset in offsets:
                i = base + offset
                if i >= n:
                    break
                leaders.append(i)
                if len(leaders) == k:
                    return tuple(leaders)


def _alignment(old, new):
    """Suggest a displacement. Only the later exact comparison permits reuse."""
    m = min(len(old), len(new))
    mid = m // 2
    if (old[:6] == new[:6] or old[mid:mid+6] == new[mid:mid+6] or
            old[m-6:m] == new[m-6:m]):
        return 0
    for a, b, sign in ((old, new, -1), (new, old, 1)):
        try:
            start = a.index(b[0], 1, 65)
        except ValueError:
            continue
        if a[start:start+6] == b[:6]:
            return sign * start
    return None


def _patch(old, new, bad):
    """Find a shared translated run with sparse exceptions, or decline."""
    m, n = len(old), len(new)
    if min(m, n) < 32 or len(bad) > 2:
        return None
    budget = max(4, n // 12)
    if n - m > budget:
        return None
    shift = _alignment(old, new)
    if shift is None:
        return None
    lo, hi = max(0, shift), min(n, m + shift)
    if lo + n - hi > budget:
        return None
    edits = set(range(lo))
    edits.update(range(hi, n))
    for a in range(lo, hi, 64):
        b = min(a + 64, hi)
        if new[a:b] != old[a-shift:b-shift]:
            for j in range(a, b):
                if new[j] != old[j - shift]:
                    edits.add(j)
                    if len(edits) > budget:
                        return None

    # Equal keys may still need repair after a watched field changed.
    for key in bad:
        start = lo
        while start < hi:
            try:
                j = new.index(key, start, hi)
            except ValueError:
                break
            edits.add(j)
            if len(edits) > budget:
                return None
            start = j + 1
    return shift, edits


def _repair(previous, items, plan, memo):
    shift, edits = plan
    n = len(items)
    if not edits:
        return previous[-shift:n-shift]
    if not shift and n == len(previous):
        result = list(previous)
    else:
        lo, hi = max(0, shift), min(n, len(previous) + shift)
        result = [None] * n
        result[lo:hi] = previous[lo-shift:hi-shift]
    for j in edits:
        result[j] = memo[items[j]]
    return tuple(result)


class _Rank:
    """Preserve an old order of the surviving clean positions."""

    def __init__(self):
        self.order = ()
        self.shift = 0
        self.edits = set()

    def select(self, values, k, plan, retain, prior, winners):
        n = len(values)
        if k == 1:
            return (values.index(max(values)),)
        if plan is not None and self.order:
            shift, edits = plan
            self.shift += shift
            if shift or n < len(prior):
                self.edits = {i + shift for i in self.edits if 0 <= i + shift < n}
            self.edits.update(edits)
            count = k + len(self.edits)
            if count <= n // 2 and len(self.order) <= 2 * n:
                # A same-size edit strictly below the old winning cutoff
                # on both sides cannot change any place on the podium.
                if not shift and n == len(prior):
                    floor = prior[winners[-1]]
                    for j in edits:
                        if values[j] >= floor or prior[j] >= floor:
                            break
                    else:
                        return winners
                # Clean survivors are still in the same relative order.
                # No clean position past the first k can be a winner.
                candidates = list(self.edits)
                for old in self.order:
                    j = old + self.shift
                    if 0 <= j < n and j not in self.edits:
                        candidates.append(j)
                        if len(candidates) == count:
                            break
                candidates.sort()
                candidates.sort(key=values.__getitem__, reverse=True)
                return tuple(candidates[:k])

        ordered = sorted(range(n), key=values.__getitem__, reverse=True)
        if retain:
            self.order = ordered
            self.shift = 0
            self.edits.clear()
        return tuple(ordered[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.memo = _Values(score, post, initial, capacity)
        self.k = k
        self.items = self.values = self.reply = None
        self.rank = _Rank()

    def apply(self, items, changes):
        memo = self.memo
        bad = memo.change(changes)
        n, k = len(items), self.k
        retain = 0 < memo.limit and n <= memo.limit
        plan = None
        if retain and self.items is not None:
            if not bad and items == self.items:
                return self.reply
            plan = _patch(self.items, items, bad)

        period = 0
        if plan is not None:
            values = _repair(self.values, items, plan, memo)
        else:
            period = _period(items)
            if period:
                block = tuple(map(memo.__getitem__, items[:period]))
                if retain or k is None:
                    copies, tail = divmod(n, period)
                    values = block * copies + block[:tail]
                else:
                    values = None
            else:
                values = tuple(map(memo.__getitem__, items))

        if k is None:
            reply = values
        elif retain and values == self.values:
            reply = self.reply
        elif period:
            reply = _period_rank(block, n, k)
            self.rank = _Rank()
        else:
            # A broad input edit can leave a nearly intact final ordering.
            if retain and plan is None and self.values is not None and self.rank.order:
                plan = _patch(self.values, values, ())
            reply = self.rank.select(values, k, plan, retain, self.values, self.reply)

        memo.trim(items, self.items, plan)
        if retain:
            self.items, self.values, self.reply = items, values, reply
        else:
            self.items = self.values = self.reply = None
            if self.rank.order:
                self.rank = _Rank()
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
