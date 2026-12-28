"""Online composition with bounded credit clocks and output-sensitive refresh."""

from collections import Counter, deque


class _Bank:
    """One clock for distinct requests to a stage. Only residents earn credit."""

    __slots__ = ("limit", "credit", "ring", "data")

    def __init__(self, capacity):
        self.limit = capacity
        self.credit = {}
        self.ring = deque()
        self.data = {}

    def prepare(self, counts):
        """Return missing inputs, evictions and a writable table for this batch."""
        credit = self.credit
        frequent = []
        single = []
        for x, n in counts.items():
            old = credit.get(x)
            if old is None:
                (frequent if n > 1 else single).append(x)
            elif old < 3:
                credit[x] = min(3, old + 2)
        if not frequent and not single:
            return single, (), self.data

        # A sweep can charge each old resident at most once. Current hits
        # have already earned enough credit to survive the entire frame.
        repeated = len(frequent)
        pending = frequent
        pending.extend(single)
        ring = self.ring
        free = self.limit - len(ring)
        probes = min(len(ring), 3 * max(0, len(pending) - free))
        dropped = []
        admitted = 0
        data = self.data
        for x in pending:
            if not free:
                while probes:
                    probes -= 1
                    victim = ring.popleft()
                    remaining = credit[victim]
                    if remaining:
                        credit[victim] = remaining - 1
                        ring.append(victim)
                    else:
                        del credit[victim], data[victim]
                        dropped.append(victim)
                        free = 1
                        break
                if not free:
                    break
            free -= 1
            credit[x] = 1 if admitted < repeated else 0
            ring.append(x)
            admitted += 1

        if admitted < len(pending):
            # Only requested hits are copied. A scan cannot enlarge the
            # persistent dictionary, even transiently, with bypassed keys.
            return pending, dropped, {x: data[x] for x in counts if x in data}
        return pending, dropped, data

    def commit(self, pending, table):
        if table is not self.data:
            for x in pending:
                if x in self.credit:
                    self.data[x] = table[x]


def _answer(items, table, k):
    values = tuple(map(table.__getitem__, items))
    if k is None:
        return values
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 4 * k <= n:
        # A coarse projection can put the entire prefix in one tie group.
        best = max(values)
        if values.count(best) >= k:
            winners = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                winners.append(i)
                start = i + 1
            return tuple(winners)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("_score", "_post", "_state", "_k", "_keys", "_raw",
                 "_deps", "_users", "_stale", "_items", "_active",
                 "_reply", "_repeated", "_prefix")

    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._state = None if initial is None else initial.copy()
        self._k = k
        self._keys = _Bank(capacity)
        self._raw = _Bank(capacity)
        self._deps = {}
        self._users = {}
        self._stale = set()
        self._items = self._active = self._reply = None
        self._repeated = False
        self._prefix = None

    def _unlink(self, key, names):
        for name in names:
            group = self._users[name]
            group.remove(key)
            if not group:
                del self._users[name]

    def _evaluate(self, pending):
        """Compute each missing or invalid source once. Track residents only."""
        score = self._score
        state = self._state
        if state is None:
            return {x: score(x) for x in pending}

        def read(name):
            seen.add(name)
            return state[name]

        direct = state.__getitem__
        residents = self._keys.credit
        deps = self._deps
        users = self._users
        raw = {}
        for x in pending:
            if x not in residents:
                raw[x] = score(x, direct)
                continue
            seen = set()
            raw[x] = score(x, read)
            old = deps.get(x)
            if old != seen:
                if old is not None:
                    self._unlink(x, old - seen)
                    added = seen - old
                else:
                    added = seen
                for name in added:
                    group = users.get(name)
                    if group is None:
                        users[name] = {x}
                    else:
                        group.add(x)
                deps[x] = seen
            self._stale.discard(x)
        return raw

    def _project(self, raw):
        bank = self._raw
        if len(raw) == 1:
            value = next(iter(raw.values()))
            credit = bank.credit.get(value)
            if credit is not None:
                bank.credit[value] = min(3, credit + 2)
                return bank.data
            counts = {value: 1}
        else:
            counts = Counter(raw.values())
        missing, _, table = bank.prepare(counts)
        post = self._post
        for value in missing:
            table[value] = post(value)
        bank.commit(missing, table)
        return table

    def _repeat(self, items):
        # Defer the credit boost until order or membership next changes.
        self._repeated = True
        if not self._stale:
            return self._reply
        pending = self._stale & self._active
        if not pending:
            return self._reply
        raw = self._evaluate(pending)
        projected = self._project(raw)
        table = self._keys.data
        k = self._k
        if k is not None:
            boundary = self._reply[-1]
            floor = table[items[boundary]]
        rebuild = False
        for x, value in raw.items():
            new = projected[value]
            old = table[x]
            if old != new:
                table[x] = new
                if rebuild:
                    continue
                if k is None or old > floor or new > floor:
                    rebuild = True
                elif old == floor or new == floor:
                    # A tied occurrence after the last winner cannot enter
                    # the prefix. Check every occurrence via one lazy set.
                    if self._prefix is None:
                        self._prefix = set(items[:boundary + 1])
                    rebuild = x in self._prefix
        if rebuild:
            self._reply = _answer(items, table, k)
            self._prefix = None
        return self._reply

    def _local(self, items):
        # No persistent entries or read traces when the capacity is zero.
        score = self._score
        keys = dict.fromkeys(items)
        if self._state is None:
            raw = {x: score(x) for x in keys}
        else:
            read = self._state.__getitem__
            raw = {x: score(x, read) for x in keys}
        post = self._post
        outputs = {v: post(v) for v in dict.fromkeys(raw.values())}
        return _answer(items, {x: outputs[v] for x, v in raw.items()}, self._k)

    def apply(self, items, changes):
        state = self._state
        if changes:
            for name, value in changes.items():
                if value != state[name]:
                    state[name] = value
                    self._stale.update(self._users.get(name, ()))
        if not items:
            return ()
        bank = self._keys
        if not bank.limit:
            return self._local(items)
        if items == self._items:
            return self._repeat(items)

        if self._repeated:
            bank.credit.update(dict.fromkeys(self._active, 3))
            self._repeated = False
        self._items = self._active = self._reply = self._prefix = None

        counts = Counter(items)
        pending, dropped, table = bank.prepare(counts)
        if state is not None:
            for x in dropped:
                self._unlink(x, self._deps.pop(x))
                self._stale.discard(x)
            if self._stale:
                pending.extend(self._stale.intersection(counts.keys()))

        if pending:
            raw = self._evaluate(pending)
            projected = self._project(raw)
            for x, value in raw.items():
                table[x] = projected[value]
            bank.commit(pending, table)
        result = _answer(items, table, self._k)
        if len(items) <= bank.limit and table is bank.data:
            self._items = items
            self._active = set(counts)
            self._reply = result
        return result


def make(score, post, initial, k, capacity):
    """Create a stream with independent bounded source and post caches."""
    return _Stream(score, post, initial, k, capacity)
