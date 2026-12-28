"""Two adaptive memoization stages and a stable positional rank filter."""

from collections import defaultdict
from itertools import islice, repeat


class _Index(dict):
    """Record each missing key once while gathering a mostly cached batch."""

    def __init__(self, entries=()):
        super().__init__(entries)
        self.pending = []

    def __missing__(self, key):
        self[key] = None
        self.pending.append(key)
        return None


class _Reads:
    """Dependencies of indexed keys in a watched stage."""

    def __init__(self, state):
        self.state = state
        self.by_field = defaultdict(set)
        self.by_item = {}
        self.seen = set()

    def read(self, field):
        self.seen.add(field)
        return self.state[field]

    def evaluate(self, fn, item):
        self.seen.clear()
        value = fn(item, self.read)
        fields = tuple(self.seen)
        self.by_item[item] = fields
        for field in fields:
            self.by_field[field].add(item)
        return value

    def remove(self, item):
        for field in self.by_item.pop(item):
            listeners = self.by_field[field]
            listeners.remove(item)
            if not listeners:
                del self.by_field[field]

    def invalidate(self, table, edits):
        stale = set()
        for name in edits:
            stale.update(self.by_field.get(name, ()))
        for item in stale:
            del table[item]
            self.remove(item)
        return stale


class _Stage:
    """Map keys to finished answers, optionally passing misses to another stage."""

    def __init__(self, fn, capacity, state=None, following=None):
        self.fn = fn
        self.capacity = capacity
        self.state = state
        self.following = following
        self.table = {}
        self.deferred = None
        self.reads = None
        self.hot = False
        self.cooldown = 0

    def _prefer_index(self, keys, reset):
        # A productive index gets a trial even if this sample misses every hit.
        if self.hot and not reset:
            return True
        sample = keys if len(keys) <= 16 else keys[:8] + keys[-8:]
        unique = set(sample)
        if 8 * (len(sample) - len(unique)) >= len(sample):
            return True
        if reset and self.cooldown:
            self.cooldown -= 1
            return False
        if self.deferred is not None:
            # Old anchors may occur anywhere after an insertion or shuffle.
            old = self.deferred[0]
            if 8 * len(old) < len(keys):
                return False
            anchors = old[:8]
            return not set(anchors).isdisjoint(keys)
        return bool(self.table) and 8 * sum(x in self.table for x in unique) >= len(unique)

    def _evaluate(self, keys, keep=None):
        if self.state is None:
            result = tuple(map(self.fn, keys))
        else:
            get = self.state.__getitem__
            if self.reads is None:
                result = tuple(map(self.fn, keys, repeat(get)))
            else:
                # Oversized batches need traces only for admitted keys.
                trace = self.reads.evaluate
                fn = self.fn
                result = tuple(trace(fn, x) if keep is None or x in keep else fn(x, get)
                               for x in keys)
        if self.following is not None:
            return self.following.run(result)
        return result

    def run(self, keys, reset=False):
        if not keys:
            if reset:
                self.deferred = None
                self.table = {}
                self.hot = False
            return ()

        indexed = self._prefer_index(keys, reset)
        limit = self.capacity
        if not indexed:
            self.table = {}
            self.reads = None
            self.hot = False
            values = self._evaluate(keys)
            # Preserve a direct batch cheaply. Delay building a dictionary
            # until we see evidence of reuse on a later frame.
            if limit:
                self.deferred = keys[:limit], values[:limit]
            return values

        if reset:
            # An untraced snapshot can suggest reuse but cannot certify it
            # across an edit. Learn the real dependencies from this point.
            self.table = {}
            if limit:
                self.reads = _Reads(self.state)
        elif self.deferred is not None:
            self.table = _Index(zip(*self.deferred))
        self.deferred = None

        table = self.table
        if table:
            values = tuple(map(table.__getitem__, keys))
            if not table.pending:
                self.hot = True
                return values
            missing, table.pending = table.pending, []
            distinct = len(table)
        else:
            table = _Index()
            missing = tuple(dict.fromkeys(keys))
            distinct = len(missing)
        keep = None
        if limit and distinct > limit:
            if len(keys) <= limit:
                keep = set(keys)
            else:
                keep = set(islice(dict.fromkeys(keys), limit))
        computed = self._evaluate(missing, keep)
        table.update(zip(missing, computed))
        values = computed if len(missing) == len(keys) else tuple(map(table.__getitem__, keys))

        if limit:
            hits = len(keys) - len(missing)
            self.hot = 8 * hits >= len(keys)
            self.table = table
            if keep is not None:
                self.table = _Index((x, table[x]) for x in keep)
                if self.reads is not None:
                    for x in self.reads.by_item.keys() - keep:
                        self.reads.remove(x)
        return values


def _unchallenged(items, values, winners, stale, table):
    """For the same input order, certify a small change without ranking again."""
    if any(items[i] in stale for i in winners):
        return False
    last = winners[-1]
    floor = values[last]
    for key in stale:
        grade = table.get(key)
        if grade is None or grade < floor:
            continue
        if grade > floor or items.index(key) < last:
            return False
    return True


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.state = None if initial is None else initial.copy()
        self.source = _Stage(score, capacity, self.state, _Stage(post, capacity))
        self.k = k
        self.previous = None
        self.pivot = None

    def _rank(self, values):
        k = self.k
        if k == 1:
            return (values.index(max(values)),)
        get = values.__getitem__
        filterable = self.source.capacity and len(values) > 4 * k
        if filterable and self.pivot is not None:
            # The old guard is only a proposal. The current row must
            # supply enough qualifying positions before we discard any.
            pivot = self.pivot
            above, equal = [], []
            for i, value in enumerate(values):
                if value > pivot:
                    above.append(i)
                elif value == pivot and len(equal) < k:
                    equal.append(i)
            if len(above) + len(equal) >= k:
                above.sort(key=get, reverse=True)
                if len(above) >= 2 * k:
                    self.pivot = get(above[2 * k - 1])
                above.extend(equal)
                return tuple(above[:k])

        order = sorted(range(len(values)), key=get, reverse=True)
        self.pivot = get(order[2 * k - 1]) if filterable else None
        return tuple(order[:k])

    def apply(self, items, changes):
        source = self.source
        reset = False
        stale = None
        if changes:
            edits = [name for name, value in changes.items()
                     if self.state[name] != value]
            self.state.update(changes)
            if edits:
                if source.reads is None:
                    reset = True
                else:
                    stale = source.reads.invalidate(source.table, edits)
                    if stale and not source.table:
                        source.hot = False
                        source.cooldown = 3

        previous = self.previous
        same = previous is not None and items == previous[0]
        if same and not reset and not stale:
            return previous[2]
        values = source.run(items, reset)
        if self.k is None:
            reply = values
        elif previous is not None and values == previous[1]:
            reply = previous[2]
        elif (same and stale and len(stale) <= 2 and source.reads is not None
              and _unchallenged(items, values, previous[2], stale, source.table)):
            reply = previous[2]
        else:
            reply = self._rank(values)
        if source.capacity and len(items) <= source.capacity:
            self.previous = items, values, reply
        else:
            self.previous = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
