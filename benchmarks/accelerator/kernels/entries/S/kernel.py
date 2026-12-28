"""Exact incremental maps and positional rankings over integer batches."""

from bisect import bisect_left, insort
from itertools import islice


def make(score, post, initial, k, capacity):
    return _Engine(score, post, initial, k, capacity)


class _Post(dict):
    __slots__ = ("fn",)

    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, raw):
        value = self[raw] = self.fn(raw)
        return value


class _Values(dict):
    """Final answers by key, plus the actual reads that justified them."""

    __slots__ = ("score", "post", "fields", "track", "seen", "deps", "users")

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.post = _Post(post)
        self.fields = None if initial is None else initial.copy()
        self.track = initial is not None and capacity > 0
        self.seen, self.deps = {}, {}
        self.users = {field: set() for field in initial} if self.track else {}

    def _read(self, field):
        self.seen[field] = None
        return self.fields[field]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif self.track:
            raw = self.score(key, self._read)
            if self.seen:
                self.deps[key] = tuple(self.seen)
                for field in self.seen:
                    self.users[field].add(key)
                self.seen.clear()
        else:
            raw = self.score(key, self.fields.__getitem__)
        value = self[key] = self.post[raw]
        return value

    def discard(self, key):
        for field in self.deps.pop(key, ()):
            self.users[field].remove(key)
        return self.pop(key, None)

    def expire(self, changes):
        if not self.track:
            self.fields.update(changes)
            return {}
        affected = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                affected.update(self.users[field])
        return {key: self.discard(key) for key in affected}

    def trim(self, cap):
        if len(self) > 2 * cap:
            self.clear()
            self.deps.clear()
            for users in self.users.values():
                users.clear()
        elif len(self) > cap:
            for key in tuple(islice(self, len(self) - cap)):
                self.discard(key)
        post = self.post
        if len(post) > 2 * cap:
            post.clear()
        elif len(post) > cap:
            for raw in tuple(islice(post, len(post) - cap)):
                del post[raw]


def _edge(left, right, length, back):
    """Common prefix or suffix by disjoint successful tuple comparisons."""
    matched = 0
    step = 1 << (length.bit_length() - 1) if length else 0
    while step:
        end = matched + step
        if end <= length:
            if back:
                same = (left[len(left) - end:len(left) - matched] ==
                        right[len(right) - end:len(right) - matched])
            else:
                same = left[matched:end] == right[matched:end]
            if same:
                matched = end
        step >>= 1
    return matched


def _sites(old, new):
    """Skip equal blocks in C. Abandon a dense edit before logging it all."""
    n = len(new)
    limit = max(8, n // 8)
    sites = []
    for start in range(0, n, 32):
        end = min(n, start + 32)
        if old[start:end] != new[start:end]:
            for i in range(start, end):
                if old[i] != new[i]:
                    sites.append(i)
            if len(sites) > limit:
                return None
    return sites


class _Engine:
    __slots__ = ("values", "k", "capacity", "items", "reply", "at", "groups",
                 "levels", "cut", "prefix", "pieces")

    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial, capacity)
        self.k, self.capacity = k, capacity
        self._forget()

    def _forget(self):
        self.items = self.reply = self.at = self.groups = self.levels = None
        self.cut = self.prefix = self.pieces = None

    def _select(self):
        groups, k = self.groups, self.k
        if len(groups) == 1:
            self.cut = next(iter(groups))
            self.prefix = (1 << k) - 1
            return tuple(range(k))
        if self.levels is None:
            self.levels = sorted(groups)
        chosen = []
        pieces = self.pieces
        for score in reversed(self.levels):
            bits = groups[score]
            start = len(chosen)
            piece = pieces.get(score) if pieces else None
            if piece:
                # Reuse a prefix of this tie, extending it if higher levels
                # now contribute fewer winners. All its bits are still valid.
                chosen.extend(piece[:k - start])
                bits &= -(2 << piece[-1])
            while bits and len(chosen) < k:
                bit = bits & -bits
                chosen.append(bit.bit_length() - 1)
                bits ^= bit
            taken = len(chosen) - start
            if taken >= 8 and (not piece or taken > len(piece)):
                pieces[score] = tuple(chosen[start:])
            if len(chosen) == k:
                self.cut, self.prefix = score, (2 << chosen[-1]) - 1
                return tuple(chosen)

    def _build(self, items, at=None):
        if at is None:
            at = {}
            for i, key in enumerate(items):
                at[key] = at.get(key, 0) | (1 << i)
        self.at = at
        values = self.values
        for key in values.keys() - at.keys():
            values.discard(key)
        if self.k is None:
            return tuple(map(values.__getitem__, items))
        groups = self.groups = {}
        self.pieces = {}
        self.levels = None
        for key, bits in at.items():
            score = values[key]
            groups[score] = groups.get(score, 0) | bits
        return self._select()

    def _resize(self, items, stale):
        old = self.items
        n, m = len(old), len(items)
        common = min(n, m)
        left = _edge(old, items, common, False)
        if max(n, m) - left <= max(8, common // 8):
            return self._patch(items, stale, range(left, max(n, m)))
        tail = _edge(old, items, common - left, True)
        if 2 * (left + tail) < max(n, m):
            return self._build(items)
        # Cut out the old middle and translate all retained occurrences
        # of a key with one shift. Only enumerate the new middle.
        keep = (1 << left) - 1
        at = {}
        for key, bits in self.at.items():
            shifted = (bits & keep) | ((bits >> (n - tail)) << (m - tail))
            if shifted:
                at[key] = shifted
        for i in range(left, m - tail):
            key = items[i]
            at[key] = at.get(key, 0) | (1 << i)
        if self.k is not None:
            return self._build(items, at)
        # Copy retained answers in two slices without a lookup per site.
        # Recheck just the dirty keys that occur in those slices.
        values = self.values
        for key in self.at.keys() - at.keys():
            values.discard(key)
        self.at = at
        middle = tuple(map(values.__getitem__, items[left:m - tail]))
        base = self.reply[:left] + middle + self.reply[n - tail:]
        if not stale:
            return base
        retained = keep | (((1 << tail) - 1) << (m - tail))
        return self._rescore(items, stale, base, retained)

    def _rescore(self, items, stale, base, retained=None):
        """The field-only path needs no log of former key locations."""
        changes = {}
        ranked = self.k is not None
        for key, old_value in stale.items():
            if retained is None:
                bits = self.at[key]
            else:
                bits = self.at.get(key, 0) & retained
                if not bits:
                    continue
            value = self.values[key]
            if value != old_value:
                if ranked:
                    changes[old_value] = changes.get(old_value, 0) ^ bits
                changes[value] = changes.get(value, 0) ^ bits
        if not changes:
            return base
        return self._rank(changes) if ranked else self._paint(items, changes, base)

    def _patch(self, items, stale, sites):
        at, values, old = self.at, self.values, self.items
        before = {}
        for i in sites:
            bit = 1 << i
            if i < len(old):
                key = old[i]
                before.setdefault(key, at[key])
                at[key] ^= bit
            if i < len(items):
                key = items[i]
                bits = at.get(key, 0)
                before.setdefault(key, bits)
                at[key] = bits | bit
        for key in stale:
            before.setdefault(key, at[key])

        changes = {}
        arriving = {} if self.k is None else None
        for key, prior in before.items():
            now = at[key]
            a = stale.get(key)
            if prior and a is None:
                a = values[key]
            if now:
                b = values[key]
            else:
                del at[key]
                values.discard(key)
                b = None
            if a == b and prior == now:
                continue
            # Symmetric differences commute even when two keys swap
            # positions or several old and new values tie.
            if prior:
                changes[a] = changes.get(a, 0) ^ prior
            if now:
                changes[b] = changes.get(b, 0) ^ now
                if arriving is not None:
                    arriving[b] = arriving.get(b, 0) | now
        if arriving is not None:
            # Ignore departures and cancel moves between equally valued keys.
            writes = {v: bits for v, group in arriving.items() if (bits := group & changes[v])}
            return self._paint(items, writes, self.reply)
        return self._rank(changes)

    def _paint(self, items, changes, base):
        n = len(items)
        if not changes:
            return base[:n]
        if 8 * sum(bits.bit_count() for bits in changes.values()) > n:
            return tuple(map(self.values.__getitem__, items))
        output = list(base[:n])
        if n > len(output):
            output.extend([0] * (n - len(output)))
        for value, bits in changes.items():
            while bits:
                bit = bits & -bits
                output[bit.bit_length() - 1] = value
                bits ^= bit
        return tuple(output)

    def _rank(self, changes):
        refresh = False
        groups = self.groups
        for score, bits in changes.items():
            if not bits:
                continue
            self.pieces.pop(score, None)
            if score > self.cut or (score == self.cut and bits & self.prefix):
                refresh = True
            previous = groups.get(score, 0)
            current = previous ^ bits
            if current:
                groups[score] = current
            else:
                del groups[score]
            if self.levels is not None and (not previous or not current):
                if len(changes) > 16:
                    self.levels = None
                elif current:
                    insort(self.levels, score)
                else:
                    self.levels.pop(bisect_left(self.levels, score))
        return self._select() if refresh else self.reply

    def apply(self, items, changes):
        old = self.items
        same = old == items
        if same and not changes:
            return self.reply
        values = self.values
        stale = values.expire(changes) if changes else {}
        if not self.capacity or len(items) > min(self.capacity, 4096):
            # Keep no ordered representation beyond the space limit.
            self._forget()
            output = tuple(map(values.__getitem__, items))
            values.trim(self.capacity)
            if self.k is None:
                return output
            order = sorted(range(len(items)), key=output.__getitem__, reverse=True)
            return tuple(order[:self.k])
        if old is None:
            result = self._build(items)
        elif same:
            if not stale:
                return self.reply
            result = self._rescore(items, stale, self.reply)
        elif len(items) != len(old):
            result = self._resize(items, stale)
        else:
            sites = _sites(old, items)
            result = self._build(items) if sites is None else self._patch(items, stale, sites)
        self.items, self.reply = items, result
        values.trim(self.capacity)
        return result
