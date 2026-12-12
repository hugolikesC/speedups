"""On-demand answers with an exact reverse index of observed dependencies."""

from operator import itemgetter


class _Engine(dict):
    """The dictionary itself maps clean question IDs to their answers."""

    __slots__ = (
        "_inputs", "_base", "_compute", "_users", "_links", "_active", "__weakref__"
    )

    def __init__(self, initial, count, compute):
        self._inputs = list(initial)
        self._base = len(initial)
        self._compute = compute
        self._users = [None] * (self._base + count)
        self._links = [None] * count
        self._active = None

    def _read(self, i):
        self._active[i] = 0
        return self._inputs[i]

    def _ask(self, p):
        # Even a cache hit creates an edge from the caller to this question.
        self._active[self._base + p] = 0
        return self[p]

    def __missing__(self, q):
        outer = self._active
        self._active = links = {}
        try:
            value = self._compute(q, self._read, self._ask)
        finally:
            self._active = outer

        # The zero placeholders are already correct for new lists. For other
        # sources, store q's position so removal needs no linear search.
        users = self._users
        for source in links:
            row = users[source]
            if row is None:
                users[source] = [q]
            else:
                links[source] = len(row)
                row.append(q)
        self._links[q] = links
        self[q] = value
        return value

    def _invalidate(self, edits):
        data = self._inputs
        users = self._users
        dirty = set()
        for i, new in edits.items():
            old = data[i]
            if old is new or (type(old) is type(new) and old == new):
                continue
            data[i] = new
            if users[i]:
                dirty.update(users[i])
                users[i] = None

        links = self._links
        while dirty:
            # A broad fan-out can cover every remaining answer. Limit a bulk
            # reset to at most eight source slots per pending question.
            if len(dirty) == len(self) and 8 * len(dirty) >= len(users):
                self.clear()
                self._users = [None] * len(users)
                self._links = [None] * len(links)
                return

            q = dirty.pop()
            source = self._base + q
            if users[source]:
                dirty.update(users[source])
                users[source] = None

            # Whole lists were detached above. For other sources, fill the
            # gap with the last subscriber and repair its recorded position.
            for source, pos in links[q].items():
                row = users[source]
                if row is not None:
                    tail = row.pop()
                    if tail != q:
                        row[pos] = tail
                        links[tail][source] = pos
            links[q] = None
            del self[q]

    def apply(self, edits, requests):
        if edits:
            self._invalidate(edits)
        if not requests:
            return ()
        if len(requests) == 1:
            return (self[requests[0]],)
        return itemgetter(*requests)(self)


def make(initial, count, compute):
    """Create an independent empty cache for one sequence of edits and requests."""
    return _Engine(initial, count, compute)
