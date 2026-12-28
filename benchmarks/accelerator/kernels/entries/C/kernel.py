"""Conditional dependency tracking with separate handling of oversized scans."""

from collections import Counter, OrderedDict
from heapq import nlargest
from itertools import chain, repeat


class _Memo(OrderedDict):
    def __init__(self, compute):
        super().__init__()
        self.compute = compute

    def __missing__(self, key):
        value = self.compute(key)
        self[key] = value
        return value


class _Field:
    __slots__ = ("value", "marked", "users")

    def __init__(self, value):
        self.value = value
        self.marked = False
        self.users = set()


class _Watch:
    def __init__(self, initial, score):
        state = self.state = initial.copy()
        cells = self.cells = {}
        links = self.links = {}
        trail = []

        def read(name):
            cell = cells.get(name)
            if cell is None:
                cell = cells[name] = _Field(state[name])
            if not cell.marked:
                cell.marked = True
                trail.append(cell)
            return cell.value

        def track(key):
            nonlocal trail
            raw = score(key, read)
            if trail:
                for cell in trail:
                    cell.marked = False
                    cell.users.add(key)
                links[key] = trail
                trail = []
            return raw

        self.track = track

    def unlink(self, key):
        for cell in self.links.pop(key, ()):
            cell.users.remove(key)
            if not cell.users:
                cell.users.clear()

    def update(self, changes, live, keep_old):
        # Install the complete patch before any callback. Inspect only the
        # smaller side of the intersection with previously observed fields.
        self.state.update(changes)
        old = {} if keep_old else None
        names = changes if len(changes) < len(self.cells) else self.cells
        for name in names:
            cell = self.cells.get(name)
            if cell is None or cell.value == self.state[name]:
                continue
            cell.value = self.state[name]
            users = cell.users
            if not users:
                continue
            if len(users) == len(live):
                # All remaining sources are stale. Independent post results
                # still hold and future reads will rebuild the field index.
                live.clear()
                self.links.clear()
                self.cells.clear()
                return None
            for key in tuple(users):
                prior = live.pop(key)
                if old is not None:
                    old[key] = prior
                self.unlink(key)
        return old


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 8 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _weighted(items, counts, table, k):
    """Find the cutoff by multiplicity, then take the earliest tied positions."""
    # The best k distinct keys already supply at least k positions. A key
    # omitted at a tie can still win, so the final scan considers all keys.
    if k * 8 < len(counts):
        order = nlargest(k, counts, key=table.__getitem__)
    else:
        order = sorted(counts, key=table.__getitem__, reverse=True)
    tiers = {}
    total = 0
    cutoff = None
    for key in order:
        score = table[key]
        if score != cutoff:
            cutoff = score
            tiers[score] = []
            above = total
        total += counts[key]
        if total >= k:
            break
    if not above and len(order) == len(counts) and table[order[-1]] == cutoff:
        return tuple(range(k))
    ties = k - above
    left = k
    for i, key in enumerate(items):
        score = table[key]
        if score < cutoff:
            continue
        if score == cutoff:
            if not ties:
                continue
            ties -= 1
        tiers[score].append(i)
        left -= 1
        if not left:
            break
    return tuple(chain.from_iterable(tiers.values()))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.k = k
        self.capacity = capacity
        self.watch = None if initial is None else _Watch(initial, score)
        self.read = None if self.watch is None else self.watch.state.__getitem__
        compute = score if self.watch is None else self.watch.track
        posts = self.posts = _Memo(post)
        self.live = _Memo(lambda key: posts[compute(key)])
        self._forget()

    def _forget(self):
        self.order = self.answer = self.first = self.cut = None

    def _unchanged(self, old):
        # Only built for a repeated resident order with actual invalidations.
        if self.first is None:
            n = len(self.order)
            self.first = dict(zip(reversed(self.order), range(n - 1, -1, -1)))
        for key, prior in old.items():
            pos = self.first.get(key)
            if pos is None:
                continue
            value = self.live[key]
            if prior == value:
                continue
            if self.k is None:
                return False
            best = max(prior, value)
            if best > self.cut or (best == self.cut and pos <= self.answer[-1]):
                return False
        return True

    def _transient(self, keys):
        # Every key here is distinct. Transient scores get a plain accessor
        # and never register subscriptions that would immediately be torn down.
        if self.read is None:
            raw = map(self.score, keys)
        else:
            raw = map(self.score, keys, repeat(self.read))
        posts = self.posts
        if len(keys) <= self.capacity:
            return tuple(map(posts.__getitem__, raw))
        raw = tuple(raw)
        unique = dict.fromkeys(raw)
        if len(unique) <= self.capacity:
            return tuple(map(posts.__getitem__, raw))
        if len(unique) == len(raw) and posts.keys().isdisjoint(unique):
            return tuple(map(posts.compute, raw))
        for x in unique:
            result = posts.get(x)
            unique[x] = posts.compute(x) if result is None else result
        return tuple(map(unique.__getitem__, raw))

    def _oversize(self, items, counts):
        live = self.live
        overlap = live.keys() & counts.keys()
        room = self.capacity - len(overlap)
        wide = len(counts) > 2 * self.capacity
        few_repeats = 8 * (len(items) - len(counts)) <= len(counts)
        if not self.capacity or (wide and few_repeats and not overlap):
            values = self._transient(counts)
            if len(counts) == len(items):
                return None, values
            return dict(zip(counts, values)), None

        table, cold = {}, []
        for key, multiplicity in counts.items():
            if key in overlap:
                table[key] = live[key]
            elif room and (not wide or multiplicity > 1):
                table[key] = live[key]
                room -= 1
            else:
                cold.append(key)
        if cold:
            table.update(zip(cold, self._transient(cold)))
        return table, None

    def _trim_posts(self):
        while len(self.posts) > self.capacity:
            self.posts.popitem(last=False)

    def _trim_sources(self, wanted):
        # At most capacity keys in the table belong to the current frame.
        self._forget()
        live = self.live
        while len(live) > self.capacity:
            key = next(iter(live))
            if key in wanted:
                live.move_to_end(key)
            else:
                live.popitem(last=False)
                if self.watch is not None:
                    self.watch.unlink(key)

    def apply(self, items, changes):
        same = self.order == items
        if changes:
            before = len(self.live)
            old = self.watch.update(changes, self.live, same)
            if len(self.live) != before:
                if not same:
                    self._forget()
                elif old is not None and self._unchanged(old):
                    self._trim_posts()
                    return self.answer
            elif same:
                return self.answer
        elif same:
            return self.answer
        if not items:
            return ()

        k = self.k
        counts = Counter(items) if len(items) > self.capacity else None
        if k is not None and counts is not None and len(counts) == 1:
            # All positions tie independently of either callback.
            return tuple(range(k))
        table, flat = self.live, None
        if counts is not None and len(counts) > self.capacity:
            table, flat = self._oversize(items, counts)

        if flat is not None:
            answer = _reply(flat, k)
        elif k is not None and counts is not None and 4 * len(counts) <= len(items):
            answer = _weighted(items, counts, table, k)
        else:
            answer = _reply(tuple(map(table.__getitem__, items)), k)

        self._trim_posts()
        if len(self.live) > self.capacity:
            self._trim_sources(counts if counts is not None else set(items))
        if len(items) <= self.capacity:
            self.order = items
            self.answer = answer
            if not same:
                self.first = None
            if k is not None:
                self.cut = self.live[items[answer[-1]]]
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
