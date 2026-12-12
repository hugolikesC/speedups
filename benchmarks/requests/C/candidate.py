"""Push change notifications through a graph learned from read and ask calls."""


class _Engine:
    __slots__ = ("_inputs", "_compute", "_values", "_state", "_deps",
                 "_users", "_active", "_plain", "_missing", "_limit",
                 "_known", "_late", "_moving", "_pressure", "_reruns",
                 "_head", "_prune", "__weakref__")

    def __init__(self, initial, count, compute):
        self._inputs = list(initial)
        self._compute = compute
        self._missing = object()
        self._values = [self._missing] * count
        self._plain = self._inputs.__getitem__
        self._limit = max(4, (len(initial) + 5) // 6)
        self._late = set()
        self._known = 0
        self._prune = self._moving = False
        self._pressure = self._reruns = 0
        self._active = None
        self._track(count)

    def _track(self, count):
        # 0 clean, 1 check children, 2 run (including first demand).
        self._state = bytearray([2]) * count
        self._head = [-1] * count
        self._deps = [None] * count
        # Questions index the front and ~i addresses input i from the end.
        self._users = [()] * (len(self._inputs) + count)

    def _read(self, i):
        self._active[~i] = None
        return self._inputs[i]

    def _ask(self, q):
        self._active[q] = None
        if self._state[q]:
            return self._refresh(q)
        return self._values[q]

    def _refresh(self, q, pending=None):
        state = self._state
        previous = self._deps[q]
        if state[q] == 1:
            # Child order is first use, even if the same child was asked
            # many times. Never inspect an old branch past a changed answer.
            for code in previous:
                if code >= 0 and state[code]:
                    self._refresh(code)
                    if state[q] == 2:
                        break
            else:
                state[q] = 0
                return self._values[q]

        caller = self._active
        self._active = deps = {}
        new = self._compute(q, self._read, self._ask)
        self._active = caller

        users = self._users
        if previous is None:
            self._known += 1
            # The very first access for a fixed q cannot depend on data.
            first = next(iter(deps), -1)
            self._head[q] = self._head[first] if first >= 0 else q
            added = deps
        elif previous != deps:
            for d in previous:
                if d not in deps:
                    group = users[d]
                    if len(group) == 1:
                        users[d] = ()
                    else:
                        group.difference_update((q,))
            added = deps.keys() - previous.keys()
        else:
            added = ()
        for d in added:
            group = users[d]
            if not group:
                users[d] = (q,)
            elif type(group) is tuple:
                users[d] = {group[0], q}
            else:
                group.add(q)
        # Always commit the observed order, even with identical membership.
        # An equal answer can still come from a different branch.
        self._deps[q] = deps
        state[q] = 0
        old = self._values[q]
        if previous is not None:
            self._reruns += 1
            if old is new or (type(old) is type(new) and old == new):
                self._prune = True
                return old  # The eager prefix relies on this identity.
            for parent in users[q]:
                # An eager refresh can precede invalidation of its parents.
                if pending is not None and not state[parent]:
                    pending.append(parent)
                state[parent] = 2
        self._values[q] = new
        return new

    def _memo(self, q):
        value = self._values[q]
        if value is self._missing:
            value = self._values[q] = self._compute(q, self._plain, self._memo)
        return value

    def _notify(self, sources, requests):
        state, users = self._state, self._users
        pending = []
        for i in sources:
            for q in users[~i]:
                if not state[q]:
                    pending.append(q)
                state[q] = 2
        # A leading chain of asks before the first read is unconditional.
        # Its endpoint is live on every request for that root. Evaluate
        # certified readers from low to high while their outputs stay equal.
        if self._prune and 0 < len(pending) <= len(requests):
            self._prune = False
            live = {self._head[q] for q in requests}
            pending.sort(reverse=True)
            while pending and pending[-1] in live:
                q = pending.pop()
                old = self._values[q]
                if self._refresh(q, pending) is not old:
                    break
        # The worklist grows only when we discover a clean parent.
        for q in pending:
            for parent in users[q]:
                if not state[parent]:
                    state[parent] = 1
                    pending.append(parent)

    def _prefer_memo(self, changed, requests):
        # Two input states with many reruns trigger a pause of 8-24
        # updates. Other rules can keep us in memo mode for longer.
        if self._state is None:
            if self._pressure:
                self._pressure -= 1
        elif self._reruns * 3 > self._known:
            pause = 24 * self._reruns // self._known if self._pressure else 0
            self._pressure = 1 + pause
        else:
            self._pressure = 0
        self._reruns = 0

        # A broad edit can still be cheap when many answers stay equal.
        values, missing = self._values, self._missing
        sparse = self._known * 3 < len(values)
        wide = changed >= self._limit
        if self._pressure > 1 or (wide and (sparse or self._pressure)):
            return True
        if sparse:
            unseen = not any(values[q] is not missing for q in requests)
            moving = self._moving and unseen
            self._moving = unseen
            return moving
        return False

    def apply(self, edits, requests):
        sources = []
        inputs = self._inputs
        users = self._users
        for i, value in edits.items():
            old = inputs[i]
            if old is value or (type(old) is type(value) and old == value):
                continue
            inputs[i] = value
            # Unobserved inputs have no old result to invalidate.
            if users is None or users[~i]:
                sources.append(i)
        if not requests:
            self._late.update(sources)
            return ()
        if self._late:
            self._late.update(sources)
            sources = self._late
            self._late = set()

        values = self._values
        state = self._state
        if sources:
            missing = self._missing
            if self._prefer_memo(len(sources), requests):
                # Forget both old graph and answers. Memo-only answers are
                # safe until the next actual input change.
                self._head = self._deps = self._users = self._state = state = None
                self._prune = False
                self._values = values = [missing] * len(values)
                self._moving = True
                self._known = 0
            elif state is None:
                # Memo-only answers carry no dependency proof.
                count = len(values)
                self._values = values = [missing] * count
                self._track(count)
                state = self._state
            else:
                self._notify(sources, requests)

        if state is None:
            return tuple(map(self._memo, requests))
        return tuple([self._refresh(q) if state[q] else values[q] for q in requests])


def make(initial, count, compute):
    """Start a private engine with no questions evaluated."""
    return _Engine(initial, count, compute)
