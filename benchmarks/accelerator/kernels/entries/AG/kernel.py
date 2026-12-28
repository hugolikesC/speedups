"""Bounded online composition with a final-value change test."""

from collections import defaultdict
from itertools import islice
from operator import itemgetter


def _rank(values, k):
    # A frequent best band can fill a short result in one forward search.
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 4 * k:
        top = max(values)
        count = values.count(top)
        if count == n:
            return tuple(range(k))
        if count >= k:
            result = []
            start = 0
            for _ in range(k):
                pos = values.index(top, start)
                result.append(pos)
                start = pos + 1
            return tuple(result)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._state = None if initial is None else initial.copy()
        self._k = k
        self._cap = capacity
        self._listeners = defaultdict(set)
        self._dirty = set()
        self._final = {}
        self._posts = {}
        self._items = self._keys = self._answer = self._witness = self._floor = None

    def apply(self, items, changes):
        state = self._state
        cap = self._cap
        listeners = self._listeners
        dirty = self._dirty
        if changes:
            if cap:
                for name, value in changes.items():
                    if state[name] != value:
                        state[name] = value
                        affected = listeners.pop(name, None)
                        if affected:
                            dirty.update(affected)
            else:
                state.update(changes)

        same = items == self._items
        final = self._final if cap else {}
        keep = None
        if same:
            if not dirty:
                return self._answer
            active = self._keys
            todo = dirty & active
            if not todo:
                return self._answer
        else:
            active = set(items)
            todo = active.difference(final) if final else active
            if cap and len(active) > cap:
                # Give overlapping keys first claim on the limited trace space.
                keep = active.difference(todo)
                keep.update(islice(todo, cap - len(keep)))
            if dirty:
                todo.update(dirty & active)

        if todo:
            score, post = self._score, self._post
            posts = self._posts if cap else {}
            unchanged = same
            floor = self._floor
            if state is not None:
                direct = state.__getitem__

                def read(name):
                    listeners[name].add(key)
                    return state[name]

            for key in todo:
                if state is None:
                    raw = score(key)
                elif not cap or (keep is not None and key not in keep):
                    raw = score(key, direct)
                else:
                    raw = score(key, read)
                value = posts.get(raw)
                if value is None:
                    posts[raw] = value = post(raw)

                if unchanged:
                    old = final[key]
                    if old == value:
                        continue
                    # Strict on both sides. A tie at the last winner can matter.
                    if floor is None or old >= floor or value >= floor:
                        unchanged = False
                final[key] = value

            if dirty:
                dirty.difference_update(todo)
            if cap and len(posts) > cap:
                # Amortize pruning by keeping the newest half of the budget.
                skip = len(posts) - (cap + 1) // 2
                self._posts = {x: posts[x] for x in islice(posts, skip, None)}
            if unchanged:
                return self._answer

        if not items:
            values = ()
        elif len(active) == 1:
            values = (final[items[0]],) * len(items)
        else:
            values = itemgetter(*items)(final)

        if cap and len(final) > cap:
            if keep is None:
                keep = active
            self._final = {x: final[x] for x in keep}
            self._listeners = defaultdict(set)
            for name, keys in listeners.items():
                retained = keys & keep
                if retained:
                    self._listeners[name] = retained
            # All retained keys are active and have been refreshed this frame.
            dirty.clear()

        k = self._k
        if k is None:
            # Distinct requests can still produce an identical ordered reply.
            answer = self._answer if not same and values == self._answer else values
        elif values == self._witness:
            answer = self._answer
        else:
            answer = _rank(values, k)

        if cap and len(items) <= cap:
            self._items, self._keys, self._answer = items, active, answer
            if k is not None:
                self._witness = values
                self._floor = values[answer[-1]]
        elif self._items is not None:
            self._items = self._keys = self._answer = self._witness = self._floor = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
